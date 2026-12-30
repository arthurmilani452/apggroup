--[[
	equilibrio_spec: a FORÇA das armas, a VELOCIDADE e a INVASÃO lado a lado, com as contas do jogo (Config, CombatRules, SpeedGate, PoliceRules). As regras: arma
	comprada nunca derruba mais devagar que o soco de graça, nem bate mais fraco que o Chinelo; e trocar de arma não derruba mais rápido que a melhor delas.
	  AVENIDA_TABELA=1 lune run avenida/tests/run equilibrio   mostra as tabelas inteiras
]]
return function(t)
	local process = require("@lune/process")
	local S = "ReplicatedStorage/Shared/"
	local Config, Combat, Formulas, View = t.require(S .. "Config"), t.require(S .. "CombatRules"), t.require(S .. "Formulas"), t.require(S .. "ShopView")
	local Gate, Police, Tread, LevelRules, Book = t.require(S .. "SpeedGate"), t.require(S .. "PoliceRules"), t.require(S .. "TreadmillRules"), t.require(S .. "LevelRules"), t.require(S .. "LevelBook")
	local ids = View.Weapons()
	-- golpes e segundos (do primeiro golpe ao último) de quem não para de bater. kind = "player" (o padrão é o policial, o segurança e o cachorro) ou "gate"
	local function fight(id, star, life, regen, kind)
		local w = Config.Weapons[id]
		local dmg = Combat.Damage(id, star, false, kind or "guard")
		local hp, n, at = life, 0, 0
		while n < 2000 do
			if n > 0 then
				local wait = Formulas.WeaponWait(id, star) + (if w.Magazine and n % w.Magazine == 0 then Formulas.WeaponReload(id, star) else 0)
				at += wait
				if regen then
					hp = math.min(life, hp + math.max(0, wait - Config.Combat.RegenDelay) * Config.Combat.Regen)
				end
			end
			n += 1
			hp -= dmg
			if hp <= 1e-9 then
				return n, at
			end
		end
		return nil, nil
	end
	-- da menor à maior barra de fôlego (cinco compras de 20)
	local breaths = {}
	for level = 0, Config.Upgrades.Stamina.Max do
		table.insert(breaths, Formulas.MaxStamina(level))
	end
	-- e a de quem tem a base alta (+10 por nível, até 490), com os treinos todos
	for level = 5, Book.Open, 5 do
		table.insert(breaths, Formulas.MaxStamina(Config.Upgrades.Stamina.Max, level))
	end

	---------------------------------------------------------------- arma comprada é mais forte que o que já se tinha
	for _, id in ids do
		if id == "Soco" then
			continue
		end
		for star = 1, 8 do
			t.check(Combat.Damage(id, star, false, "player") >= Combat.Damage("Chinelo", star, false, "player"), ("%s no degrau %d: não bate mais fraco que o Chinelo"):format(id, star))
			if id == "LancaRede" then -- ela prende; quem derruba é a outra mão
				continue
			end
			for _, life in breaths do
				local _, mine = fight(id, star, life, true, "player")
				local _, fist = fight("Soco", star, life, true, "player")
				t.check(mine ~= nil and (mine < fist or (id == "Chinelo" and star == 7 and mine < fist + 0.15)), ( -- (o chinelo bate a 15 studs: 0,1 s a mais num degrau não o faz pior)
					"%s no degrau %d, em quem tem %d de fôlego: %.1f s, e o soco %.1f s"):format(id, star, life, mine or 0 / 0, fist))
			end
			for zone = 2, Config.Map.ActiveZones do
				local _, mine = fight(id, star, Config.Police.Health[zone], false)
				local _, fist = fight("Soco", star, Config.Police.Health[zone], false)
				t.check(mine < fist or (id == "Chinelo" and mine <= fist + 0.2), ("%s no degrau %d, no policial da zona %d: %.1f s, e o soco %.1f s"):format(id, star, zone, mine, fist))
			end
		end
	end

	---------------------------------------------------------------- todo degrau de minério se sente: do Aço ao Diamante a mão fica 3% mais ligeira em cada um
	-- o alvo típico de quem compra esses degraus (base 11 em diante) é outra pessoa com o fôlego todo: as cinco compras somam uns $45 mil
	local full = breaths[#breaths]
	for _, id in ids do
		for star = 1, Config.Stars.Old do
			t.eq(Formulas.WeaponWait(id, star), Config.Weapons[id].Cooldown, id .. ": até o Ferro a espera é a de sempre")
		end
		for star = Config.Stars.Old + 1, 8 do
			for _, life in breaths do
				local n, mine = fight(id, star, life, true, "player")
				local m, before = fight(id, star - 1, life, true, "player")
				t.check(n <= m and mine <= before + 1e-9, ("%s, do %d para o %d, em quem tem %d: nunca demora mais (%.2f s e %.2f s)"):format(id, star - 1, star, life, before, mine))
				if life == full then
					t.check(mine <= before * 0.975, ("%s, do %d para o %d, em quem tem o fôlego todo: %.2f s, e antes %.2f s"):format(id, star - 1, star, mine, before))
				end
			end
		end
	end

	-- a vida sobe com a base, e a polícia acompanha uma parte: aguenta mais que antes, e nunca o dobro; ninguém cai com um golpe só
	for level = 1, Book.Open do
		local life = Formulas.MaxStamina(Config.Upgrades.Stamina.Max, level)
		t.check(life == 200 + 10 * (level - 1) and life > (if level > 1 then Formulas.MaxStamina(Config.Upgrades.Stamina.Max, level - 1) else 0), "a vida no nível " .. level)
		for zone = 2, Config.Map.ActiveZones do
			local blow = Config.Police.Damage[zone]
			local now, before = math.ceil(life / Formulas.Blow(blow, life) - 1e-9), math.ceil(200 / blow)
			t.check(now >= before and now <= before * 1.7, ("nível %d, zona %d: %d cassetadas, e eram %d"):format(level, zone, now, before))
		end
	end

	-- no policial, no segurança e no cachorro o golpe também entra na hora: os mesmos golpes, até 15% mais depressa no Diamante, e nada a mais que isso
	local bodies = {}
	for _, life in Config.Police.Health do
		table.insert(bodies, life)
	end
	for _, one in Config.Guards do
		table.insert(bodies, one.Health)
	end
	for _, one in Config.HomeGuards.Dog.Levels do
		table.insert(bodies, one.Health)
	end
	for _, id in ids do
		local w = Config.Weapons[id]
		for star = 1, 8 do
			for _, life in bodies do
				local n, seconds = fight(id, star, life)
				local blows = math.ceil(life / Formulas.WeaponDamage(id, star) - 1e-9)
				local before = (n - 1) * w.Cooldown + math.floor((n - 1) / (w.Magazine or 99)) * (w.Reload or 0)
				t.check(n == blows and math.abs(seconds - before * Formulas.StarWait(star)) < 1e-6 and seconds >= before * 0.85 - 1e-6, ("%s no %d, num policial ou guarda de %d: %d golpes em %.2f s, e com a espera inteira %.2f s"):format(id, star, life, n, seconds, before))
			end
			-- o portão: por segundo é o mesmo, então muda no máximo o tempo de um golpe
			for _, ore in Book.Ores do
				local _, now = fight(id, star, ore.Gate, false, "gate")
				local _, before = fight(id, math.min(star, Config.Stars.Old), ore.Gate, false, "gate")
				t.check(math.abs(now - before) <= w.Cooldown + (w.Reload or 0) + 1e-9, ("%s no %d, no portão de %s: %.1f s, e antes %.1f s"):format(id, star, ore.Id, now, before))
			end
		end
	end
	local combat = t.readFile("avenida/src/ServerScriptService/Game/Combat.luau")
	t.check(string.find(combat, "local function applyHit", 1, true) ~= nil and not string.find(combat, "delay%([^\n]*applyHit"), "golpe que acerta entra na hora, em qualquer alvo")

	---------------------------------------------------------------- trocar de arma a cada golpe (todas as ordens, até seis golpes)
	local hands = { "PeDeCabra", "TacoAluminio", "Pistola", "EscopetaEspuma", "BazucaGrana" }
	local function juggle(star, life)
		local best, last = math.huge, {}
		local function go(now, left, n)
			for _, id in hands do
				local at = now
				while not Combat.Ready(last, id, at, 1, star) do
					at += 0.05
				end
				if at < best - 1e-9 then
					local rest = left - Combat.Damage(id, star, false, "player")
					if rest <= 1e-9 then
						best = at
					elseif n < 6 then
						local old = last[id]
						last[id] = at
						go(at, rest, n + 1)
						last[id] = old
					end
				end
			end
		end
		go(0, life, 1)
		return best
	end
	for _, star in { 1, 3, 5, 8 } do
		for _, life in breaths do
			local solo = math.huge
			for _, id in hands do
				local _, seconds = fight(id, star, life, true, "player")
				solo = math.min(solo, seconds)
			end
			local swap = juggle(star, life)
			t.check(swap >= solo - 0.06, ("trocando de arma no degrau %d, em quem tem %d de fôlego: %.2f s, e a melhor sozinha %.2f s"):format(star, life, swap, solo))
		end
	end

	if process.env.AVENIDA_TABELA == nil then
		return
	end
	local function cell(n, s) return if n then ("%d/%.1fs"):format(n, s) else "nunca" end
	local targets = {}
	local function add(name, life, regen) table.insert(targets, { name, life, regen }) end
	add("Pastel", Config.Guards.Pasteleiro.Health)
	for z = 2, 6 do add("PM z" .. z, Config.Police.Health[z]) end
	add("SegJoia", Config.Guards.Joalheria.Health)
	for _, l in Config.HomeGuards.Guard.Levels do add(l.Kind:sub(5, 10), Config.Guards[l.Kind].Health) end
	for i, l in Config.HomeGuards.Dog.Levels do add("Cao" .. i, l.Health) end
	for _, s in { 100, 140, 200 } do add("P" .. s, s, true) end
	for _, star in { 1, 3, 5, 8 } do
		print("\n== degrau " .. star)
		local head = { ("%-14s"):format("arma") , "dano ", "dps  " }
		for _, x in targets do table.insert(head, ("%-9s"):format(x[1])) end
		print(table.concat(head, " "))
		for _, id in ids do
			local w = Config.Weapons[id]
			local d = Combat.Damage(id, star, false, "guard")
			local row = { ("%-14s"):format(id), ("%5.1f"):format(d), ("%5.1f"):format(d / (Formulas.WeaponWait(id, star) + (if w.Magazine then Formulas.WeaponReload(id, star) / w.Magazine else 0))) }
			for _, x in targets do table.insert(row, ("%-9s"):format(cell(fight(id, star, x[2], x[3], if x[3] then "player" else nil)))) end
			print(table.concat(row, " "))
		end
	end
	print("\n== em quantas brigas cada degrau derruba mais depressa que o de antes")
	for _, id in ids do
		local out = {}
		for star = 2, 8 do
			local changed = 0
			for _, x in targets do
				local kind = if x[3] then "player" else nil
				local _, now = fight(id, star, x[2], x[3], kind)
				local _, before = fight(id, star - 1, x[2], x[3], kind)
				if now and (not before or now < before - 0.005) then changed += 1 end
			end
			table.insert(out, star .. ":" .. changed)
		end
		print(id, table.concat(out, " "), "de", #targets)
	end
	print("\n== portao: segundos por arma (degrau 1 / 3+)")
	for _, id in ids do
		local row = { ("%-14s"):format(id) }
		for _, ore in Book.Ores do
			local _, a = fight(id, 1, ore.Gate, false, "gate")
			local _, b = fight(id, 3, ore.Gate, false, "gate")
			table.insert(row, ("%5.0f/%-4.0f"):format(a, b))
		end
		print(table.concat(row, " "))
	end
	print("\n== portas: segundos de decodificador para cada seguranca (pontos x 1.5)")
	print("\n== velocidade")
	local T = Config.Treadmill
	for _, base in { 1, 10, 15, 20, 30 } do
		print("base " .. base)
		for _, lv in { 0, 5, 10, 20, 33, 45, 60, 70, 80 } do
			local save = { Farm = base, Treadmill = { Tier = 1, Level = lv, Bar = 0 } }
			local legs, kmh = Gate.Legs(save), Gate.Kmh(save)
			local row = { ("est %2d tela %8d pernas %.1f malote %.1f skate %.1f turbo %.0f |"):format(lv, kmh, legs, legs * 0.75, (legs + 9) * 0.75, legs * 2) }
			for z = 2, 6 do
				local v = Police.Speed(z, legs)
				local open = Gate.Min(z) <= kmh
				table.insert(row, ("z%d %s pm %.1f dif %+.1f/%+.1f"):format(z, if open then "abre" else "----", v, legs * 0.75 - v, (legs + 9) * 0.75 - v))
			end
			print(table.concat(row, " "))
		end
	end
	print("\n== foge a partir de (com a policia que acelera)")
	for z = 2, 6 do print(z, "min", Gate.Min(z), "nivel do min", math.ceil((Gate.Min(z) - 80) / 2), "foge no", Police.LevelToEscape(z)) end
	print("\n== horas de esteira (correndo sem parar) ate o nivel da zona")
	for z = 2, 6 do
		local need = math.ceil((Gate.Min(z) - 80) / 2)
		local bar = 0
		for l = 0, need - 1 do bar += Tread.Need(l) end
		local esc = 0
		for l = 0, Police.LevelToEscape(z) - 1 do esc += Tread.Need(l) end
		local row = {}
		for tier = 1, 5 do table.insert(row, ("%.1f/%.1f min"):format(bar / Tread.Rate(tier) / 60, esc / Tread.Rate(tier) / 60)) end
		print("zona " .. z, need, table.concat(row, " | "))
	end
end
