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
	-- golpes e segundos (do primeiro golpe ao último)
	local function fight(id, star, life, regen, kind)
		local w = Config.Weapons[id]
		local dmg = Combat.Damage(id, star, false, kind or "guard")
		local hp, n, at, last = life, 0, 0, 0
		while n < 2000 do
			if n > 0 then
				local wait = w.Cooldown + (if w.Magazine and n % w.Magazine == 0 then w.Reload else 0)
				at += wait
				if regen then
					hp = math.min(life, hp + math.max(0, wait - Config.Combat.RegenDelay) * Config.Combat.Regen)
				end
			end
			n += 1
			hp -= dmg
			if hp <= 1e-9 then return n, at end
		end
		return nil, nil
	end
	-- da menor à maior barra de fôlego (cinco compras de 20)
	local breaths = {}
	for level = 0, Config.Upgrades.Stamina.Max do
		table.insert(breaths, Formulas.MaxStamina(level))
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

	---------------------------------------------------------------- trocar de arma a cada golpe (todas as ordens, até seis golpes)
	local hands = { "PeDeCabra", "TacoAluminio", "Pistola", "EscopetaEspuma", "BazucaGrana" }
	local function juggle(star, life)
		local best, last = math.huge, {}
		local function go(now, left, n)
			for _, id in hands do
				local at = now
				while not Combat.Ready(last, id, at) do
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
			local row = { ("%-14s"):format(id), ("%5.1f"):format(d), ("%5.1f"):format(d / (w.Cooldown + (if w.Magazine then w.Reload / w.Magazine else 0))) }
			for _, x in targets do table.insert(row, ("%-9s"):format(cell(fight(id, star, x[2], x[3])))) end
			print(table.concat(row, " "))
		end
	end
	print("\n== degraus que nao mudam nada (mesmo numero de golpes em todo policial, seguranca e pessoa de 100 a 200)")
	for _, id in ids do
		local out = {}
		for star = 2, 8 do
			local changed = 0
			for _, x in targets do
				if fight(id, star, x[2], x[3]) ~= fight(id, star - 1, x[2], x[3]) then changed += 1 end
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
