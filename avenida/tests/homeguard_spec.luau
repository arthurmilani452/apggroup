-- Os guardas da casa: as contas do cachorro e do segurança (Shared/HomeGuardRules) e a briga deles com um ladrão da mesma fase do jogo.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/HomeGuardRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local HomeLayout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local C = Config.HomeGuards
	local D, G = C.Dog, C.Guard

	-- os números que o dono viu (26/12) ------------------------------------------------------------------------------------
	local DOG_PRICE = { 2500, 30e3, 300e3, 1.5e6, 7e6 }
	local GUARD_PRICE = { 8e3, 80e3, 600e3, 3e6, 12e6 }
	t.eq(#D.Levels, 5, "cinco cachorros")
	t.eq(#G.Levels, 5, "cinco seguranças")
	for i = 1, 5 do
		t.eq(R.Price("Dog", i), DOG_PRICE[i], "o preço do cachorro " .. i)
		t.eq(R.Price("Guard", i), GUARD_PRICE[i], "o preço do segurança " .. i)
		t.check(Config.Guards[G.Levels[i].Kind] ~= nil, "o segurança " .. i .. " tem corpo e força no Config.Guards")
		t.eq(Config.Guards[G.Levels[i].Kind].By, "house", "é ele quem joga a pessoa na rua")
		if i > 1 then
			for _, key in { "Price", "Health", "Damage", "Speed" } do
				t.check(D.Levels[i][key] > D.Levels[i - 1][key], "o cachorro " .. i .. " é maior que o de antes em " .. key)
			end
			local now, before = Config.Guards[G.Levels[i].Kind], Config.Guards[G.Levels[i - 1].Kind]
			for _, key in { "Health", "Damage", "Speed", "Sight" } do
				t.check(now[key] > before[key], "o segurança " .. i .. " é maior que o de antes em " .. key)
			end
		end
	end
	t.eq(R.Price("Dog", 6), nil, "não há sexto cachorro")
	t.eq(R.Price("Dog", 0), nil, "nem nível zero")
	t.eq(R.Price("Gato", 1), nil, "nem gato")
	t.check(G.Levels[5].Kind and Config.Guards[G.Levels[5].Kind].Speed < Config.Indoors.Top, "dentro da casa ninguém é mais rápido que a pessoa")

	-- o save -------------------------------------------------------------------------------------------------------------
	local function same(got, dog, guard, name, msg)
		t.eq(got.Dog, dog, msg .. ": cachorro")
		t.eq(got.Guard, guard, msg .. ": segurança")
		t.eq(got.Name, name, msg .. ": nome")
	end
	same(R.Clean(nil), 0, 0, 0, "save antigo")
	same(R.Clean("x"), 0, 0, 0, "texto")
	same(R.Clean({ Dog = 0 / 0, Guard = math.huge, Name = -2 }), 0, 0, 0, "números estragados")
	same(R.Clean({ Dog = 9, Guard = 2.7, Name = 999 }), 5, 2, 0, "além do último, quebrado e nome que não existe")
	same(R.Clean({ Dog = "3", Guard = true, Name = "Rex" }), 0, 0, 0, "tipo errado")
	local raw = { Dog = 2, Guard = 1, Name = 3 }
	local clean = R.Clean(raw)
	t.check(clean ~= raw, "sempre uma tabela nova")
	same(clean, 2, 1, 3, "o save bom passa igual")
	t.eq(R.Clean({ Out = 12.9 }).Out, 12, "quantos ladrões eles já puseram para correr")
	t.eq(R.Clean({ Out = -3 }).Out, 0, "nunca menos que zero")
	t.eq(R.DogName(1), C.Names[1], "o primeiro nome")
	t.eq(R.DogName(0), nil, "0 = o de fábrica")
	local seen = {}
	for _, name in C.Names do
		t.check(not seen[name], "nome repetido: " .. name)
		seen[name] = true
		t.check((utf8.len(name) or 99) <= 10, "cabe na plaquinha: " .. name)
	end

	-- o quintal ----------------------------------------------------------------------------------------------------------
	local rx, rz = R.Rest()
	local dx, dz = R.Door()
	t.check(math.abs(math.sqrt(dx * dx + dz * dz) - 1) < 1e-9, "a porta olha para um lado só")
	t.check(dx < 0 and dz > 0, "a porta da casinha olha para o caminho e um pouco para a rua")
	t.check(R.InYard(rx, rz), "ele deita dentro do quintal")
	t.check(not R.InYard(0, 40), "a rua não é quintal")
	t.check(not R.InYard(31, 0), "nem o outro lado do muro")
	local function inside(box, x, z)
		return x > box[1] - D.Body and x < box[2] + D.Body and z > box[3] - D.Body and z < box[4] + D.Body
	end
	-- o puxadinho dos níveis 2 e 3 fica no meio do quintal de trás: o cachorro dá a volta, não passa por dentro dele
	do
		local boxes = R.Boxes(2)
		local x, z, arrived = R.Way(-20, -26, 20, -26, boxes)
		t.check(not arrived and not (z < -19 and x > -8 and x < 8), "de um lado ao outro do quintal, no nível 2, não é reto (" .. x .. ", " .. z .. ")")
		x, z, arrived = R.Way(-20, -26, 20, -26, R.Boxes(1))
		t.check(arrived and x == 20, "no 1, sem o puxadinho, é")
	end
	for _, house in { 1, 2, 3, 4, 5, 10, 30 } do -- o nível da base: o barraco e, da Pedra em diante, o prédio com a portaria
		local boxes = R.Boxes(house)
		for i, box in boxes do
			t.check(box[1] < box[2] and box[3] < box[4], "caixa " .. i .. " certa")
			t.check(not inside(box, rx, rz), "nada em cima de onde ele deita (casa " .. house .. ", caixa " .. i .. ")")
			t.check(not inside(box, D.GateAt[1], D.GateAt[2]), "nem de onde ele late (casa " .. house .. ")")
			for k = -4, 4, 2 do
				t.check(not inside(box, k * 0.6, 20), "o caminho do portão até a casa fica livre")
			end
		end
		-- de qualquer ponto do quintal a qualquer outro: chega, sem entrar em nada e sem sair do quintal
		local spots = { { rx, rz }, { 0, 29.5 }, { 0, 2 }, { 25, -28 }, { -25, -28 }, { 0, -31 }, { -26, 20 }, { 26, 14.8 }, { -9, 8 }, { 17.4, 9 }, { -18.1, 8 }, { 0, -14 }, { 27, 31.9 } }
		for _, from in spots do
			for _, to in spots do
				local x, z = from[1], from[2]
				local steps, run = 0, 0
				while steps < 40 do
					local wx, wz, last = R.Way(x, z, to[1], to[2], boxes)
					run += math.sqrt((wx - x) ^ 2 + (wz - z) ^ 2)
					x, z = wx, wz
					steps += 1
					if last then
						break
					end
				end
				t.check(steps < 12, string.format("casa %d: de (%g, %g) a (%g, %g) chega", house, from[1], from[2], to[1], to[2]))
				t.check(run < 150, "sem dar volta à toa")
				for _, box in boxes do
					t.check(not inside(box, x, z) or math.abs(x) < 1e-9 and false, string.format("casa %d: não para dentro de nada (%g, %g)", house, x, z))
				end
				t.check(math.abs(x) <= D.Yard.X + 1e-6 and z >= D.Yard.Z0 - 1e-6 and z <= D.Yard.Z1 + 1e-6, "nem passa do muro")
			end
		end
	end

	-- a cabeça dele -------------------------------------------------------------------------------------------------------
	local function names(events)
		local list = {}
		for _, e in events do
			table.insert(list, e[1])
		end
		return table.concat(list, ",")
	end
	local dt = D.Tick
	local dog = R.NewDog(1, 0)
	t.eq(dog.State, "home", "nasce em casa")
	t.eq(names(R.Step(dog, { Now = 0.1, Dt = dt, House = 1, Prey = {} })), "", "sem ninguém nada acontece")
	local now = 0
	local function run(seconds, prey, stop)
		local log = {}
		local till = now + seconds
		while now < till do
			now += dt
			local events = R.Step(dog, { Now = now, Dt = dt, House = 1, Prey = if type(prey) == "function" then prey() else prey or {} })
			for _, e in events do
				table.insert(log, { e[1], now, e[2] })
				if stop and e[1] == stop then
					return log
				end
			end
		end
		return log
	end
	local log = run(D.Sleep + 1)
	t.eq(log[1] and log[1][1], "sleep", "sozinho, dorme")
	t.eq(dog.State, "sleep", "e fica dormindo")

	-- entrou alguém pelo portão
	local thief = { Id = 7, X = 0, Z = 28, Fx = 0, Fz = -1 }
	local start = now
	log = run(6, { thief }, "bite")
	t.eq(log[1][1], "warn", "primeiro rosna")
	t.eq(log[1][3], 7, "para quem entrou")
	t.eq(log[2][1], "chase", "depois corre")
	t.check(math.abs(log[2][2] - log[1][2] - D.Warn) <= dt + 1e-6, "dá tempo de voltar para a rua")
	t.eq(log[3][1], "bite", "e morde")
	t.check(log[3][2] - start < 2.5, "chega logo")
	t.eq(dog.State, "hold", "fica pendurado")
	run(dt, { thief })
	t.check(math.abs(dog.X - 0) < 1e-6 and math.abs(dog.Z - (28 + D.Back)) < 1e-6, "atrás da pessoa")
	thief.Z = 45
	run(dt * 2, { thief })
	t.check(dog.Z > 40, "quem sai com ele pendurado o leva junto")
	thief.Z = 20
	log = run(D.Hold + 0.2, { thief }, "release")
	t.eq(log[#log][1], "release", "e solta")
	local free = now
	log = run(5, { thief }, "bite")
	t.check(now - free >= D.Cooldown - 1e-6, "só morde de novo depois do descanso: é a hora de bater nele")
	t.check(now - free < D.Cooldown + 0.6, "e não demora mais que isso")

	-- a pessoa foi embora: olha, volta e deita
	run(D.Hold + 0.3, {})
	t.eq(dog.State, "look", "ficou olhando")
	log = run(20)
	t.eq(log[1] and log[1][1], "home", "e voltou para casa")
	t.check(math.abs(dog.X - rx) < 0.1 and math.abs(dog.Z - rz) < 0.1, "no lugar dele")

	-- nunca passa do muro, nem atrás de quem está encostado nele por fora
	local worst = 0
	thief.X, thief.Z = 27, 31.8
	for _ = 1, 60 do
		run(dt, { thief })
		if dog.State ~= "hold" then
			worst = math.max(worst, math.abs(dog.X), math.abs(dog.Z))
		end
	end
	t.check(worst <= 32.41, "o cachorro não sai do quintal")
	run(30)

	-- pancadas: cai com as da mesma fase, fica tonto e volta inteiro
	t.eq(R.Hurt(dog, 19, now), false, "a primeira não derruba")
	t.eq(R.Hurt(dog, 19, now), false, "nem a segunda")
	t.eq(R.Hurt(dog, 19, now), true, "a terceira derruba")
	t.eq(R.Hurt(dog, 19, now), false, "caído não apanha")
	t.eq(dog.State, "down", "tonto")
	thief.X, thief.Z = 0, 20
	log = run(D.Down - 0.5, { thief })
	t.eq(#log, 0, "tonto não faz nada, nem com o ladrão ali")
	log = run(1, {})
	t.eq(log[1] and log[1][1], "up", "levanta")
	t.eq(dog.Health, D.Levels[1].Health, "com a vida cheia")
	run(20)

	-- casca de banana
	t.eq(R.Slip(dog, 2, now), true, "escorrega")
	t.eq(R.Slip(dog, 2, now), false, "uma vez só")
	log = run(1.8, { thief })
	t.eq(#log, 0, "no chão não morde")
	log = run(3, { thief }, "bite")
	t.eq(log[1][1], "warn", "e volta ao que fazia")
	t.eq(R.Slip(dog, 2, now), false, "pendurado não escorrega")
	run(30)

	-- o portão: corre até ele, late, e volta quando param
	R.Gate(dog, now)
	run(D.Gate - 0.5)
	t.eq(dog.State, "bark", "late no portão")
	t.check(math.abs(dog.X - D.GateAt[1]) < 0.6 and math.abs(dog.Z - D.GateAt[2]) < 0.6, "do lado de dentro dele")
	t.check(math.abs(math.cos(dog.Yaw) + 1) < 1e-6, "olhando a rua")
	log = run(20)
	t.eq(dog.State, "home", "e depois volta")

	-- carinho
	t.eq(R.Pet(dog, now), true, "deitado em casa, aceita")
	t.eq(dog.State, "pet", "de barriga para cima")
	t.eq(R.Pet(dog, now), false, "um de cada vez")
	run(D.Pet.Seconds + 0.2)
	t.check(dog.State == "back" or dog.State == "home", "acabou")
	t.eq(R.Pet(dog, now), false, "com um respiro entre um e outro")
	run(D.Pet.Rest + 0.3)
	t.eq(R.Pet(dog, now), true, "e de novo")
	log = run(0.3, { thief })
	t.eq(log[1] and log[1][1], "warn", "ladrão no meio do carinho: levanta na hora")
	t.eq(R.Pet(dog, now), false, "trabalhando não quer carinho")

	-- a briga: um ladrão com a arma e o fôlego da mesma fase passa pelos dois, mas sai machucado; de mão vazia, não passa ---------------------
	local STAGE = { -- a arma de quem está nessa fase e quantas estrelas; o nível do fôlego
		{ Weapon = "Chinelo", Star = 1, Stamina = 0 },
		{ Weapon = "TacoMadeira", Star = 1, Stamina = 1 },
		{ Weapon = "PeDeCabra", Star = 1, Stamina = 3 },
		{ Weapon = "TacoAluminio", Star = 1, Stamina = 4 },
		{ Weapon = "TacoAluminio", Star = 3, Stamina = 5 },
	}
	local Combat = t.require("ReplicatedStorage/Shared/CombatRules")
	local function fight(level, weapon, star, stamina)
		local def = Config.Weapons[weapon]
		local hit = Combat.Damage(weapon, star, false, "guard")
		-- o cachorro: uma mordida ao chegar; ele fica pendurado Hold e descansa Cooldown, e é no descanso que a pessoa bate
		local dogDef, guard = D.Levels[level], Config.Guards[G.Levels[level].Kind]
		local hits, bites, taken = math.ceil(dogDef.Health / hit), 1, 0
		local swing, open = 0, 0
		while hits > 0 do
			-- nesta abertura cabem quantas pancadas?
			open = math.floor(D.Cooldown / def.Cooldown) + 1
			hits -= open
			if hits > 0 then
				bites += 1
			end
			swing += 1
			if swing > 100 then
				break
			end
		end
		taken += bites * dogDef.Damage
		-- o segurança: bate ao chegar e a cada Cooldown; a pessoa também
		local need = math.ceil(guard.Health / hit)
		local time = (need - 1) * def.Cooldown
		taken += (math.floor(time / guard.Cooldown) + 1) * guard.Damage
		return Formulas.MaxStamina(stamina) - taken, math.ceil(dogDef.Health / hit), need
	end
	for level, s in STAGE do
		t.check(Config.Weapons[s.Weapon] ~= nil, "a arma da fase " .. level .. " existe")
		local left, forDog, forGuard = fight(level, s.Weapon, s.Star, s.Stamina)
		t.eq(forDog, 3, "fase " .. level .. ": o cachorro cai com 3")
		t.eq(forGuard, 4, "fase " .. level .. ": o segurança cai com 4")
		t.check(left > 0, "fase " .. level .. ": quem está preparado passa pelos dois (sobrou " .. left .. ")")
		t.check(left < Formulas.MaxStamina(s.Stamina) * 0.6, "fase " .. level .. ": mas sai machucado (sobrou " .. left .. ")")
		if level >= 2 then
			t.check(fight(level, "Soco", 1, s.Stamina) < 0, "fase " .. level .. ": de mão vazia não passa")
		end
	end

	-- onde o segurança fica: no salão, sem estar em cima de nada ----------------------------------------------------------------------------
	local room = HomeLayout.Room
	t.check(G.Post.X > room.X0 + 2 and G.Post.X < room.X1 - 2 and G.Post.Z > room.Z0 + 2 and G.Post.Z < room.Z1 - 2, "o posto fica dentro do salão")
	local HomeRules = t.require("ReplicatedStorage/Shared/HomeRules")
	for level = 1, 4 do
		t.check(not HomeRules.InFurniture(level, G.Post.X, 3, G.Post.Z), "e não em cima de um móvel (casa " .. level .. ")")
	end
	-- o voo de quem foi posto para fora passa por cima do portão e cai na rua
	t.check(C.Toss.At + C.Toss.Fly < Config.Combat.KnockTime, "ele cai no chão antes de poder levantar")
	t.check(C.Toss.To[2] > 34 + 5, "do lado de fora do portão")
	local k = (34 + 2) / (C.Toss.To[2] + 2)
	t.check(4 * C.Toss.High * k * (1 - k) > 9.5, "por cima do portão")
end
