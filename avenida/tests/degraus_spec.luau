--[[
	Os OITO DEGRAUS das armas (a estrela do save de 1 a 8, um minério cada): até onde estão à venda, quanto custam, quanta força dão, e a conta da briga: ninguém cai com
	um acerto só, e nem o policial, o segurança e o guarda da casa viram nada. Prova com o jogo aberto até o nível 10 (hoje) e até o 30.
]]
return function(t)
	local SHARED = "ReplicatedStorage/Shared/"
	local Config, Formulas, PR, Book = t.require(SHARED .. "Config"), t.require(SHARED .. "Formulas"), t.require(SHARED .. "PurchaseRules"), t.require(SHARED .. "LevelBook")
	local Combat, View, Format = t.require(SHARED .. "CombatRules"), t.require(SHARED .. "ShopView"), t.require(SHARED .. "Format")
	local open = Book.Open
	local ids = View.Weapons()
	t.eq(#ids, 10, "as dez armas à venda")
	t.eq(#Book.Ores, 8, "oito minérios, oito degraus")

	-- até que degrau: o do minério mais alto que já abriu, nunca menos que o 3
	for level, top in { [1] = 3, [6] = 3, [9] = 3, [10] = 3, [11] = 4, [14] = 4, [15] = 5, [19] = 6, [22] = 6, [23] = 7, [27] = 8, [30] = 8 } do
		Book.Open = level
		t.eq(Formulas.TopStar(), top, "com o jogo aberto até o " .. level)
	end

	local function save(id, star, wallet, parts)
		return { Wallet = wallet, Parts = parts, Weapons = { [id] = star }, Blueprints = {}, Farm = 1 }
	end
	for _, level in { 10, 30 } do
		Book.Open = level
		local top = Formulas.TopStar()
		for _, id in ids do
			local p = save(id, 1, 1e22, 1e6)
			for star = 2, top do
				local money, parts = Formulas.StarCost(id, star)
				local before = p.Wallet
				t.check(PR.Apply(p, "Star", id), id .. " sobe ao " .. star)
				t.check(p.Weapons[id] == star, "e fica no " .. star)
				t.check(before - p.Wallet == money or before > 1e15, "cobrando o preço")
				local broke = save(id, star - 1, if money > 1e15 then money * 0.999 else money - 1, parts)
				t.eq(select(3, PR.Validate(broke, "Star", id)), "NO_MONEY", id .. ": um a menos não compra o " .. star)
				t.eq(select(3, PR.Validate(save(id, star - 1, money, parts - 1), "Star", id)), "NO_PARTS", id .. ": e nem sem as peças")
			end
			t.eq(select(2, PR.Apply(p, "Star", id)), "MAX_LEVEL", id .. ": para no " .. top .. " com o jogo no " .. level)
			t.eq(View.Button(p, "Weapon", id).Key, if top == 8 then "SHOP_BTN_MAX" else "SHOP_BTN_ORE", id .. ": e o botão diz por quê")
		end
	end

	-- o preço e a força: do 1 ao 3 como sempre foi; daí em diante os minutos da máquina daquele minério
	for _, id in ids do
		local w = Config.Weapons[id]
		local base = if w.Price > 0 then (w.Worth or w.Price) else Config.Stars.PunchPrice -- (Worth: o Chinelo ficou mais barato, os minérios dele não)
		local last, strong = 0, 0
		for star = 1, 8 do
			local force = Formulas.WeaponDamage(id, star)
			t.check(force > strong, id .. ": o degrau " .. star .. " bate mais forte")
			strong = force
			if star == 1 then
				continue
			end
			local money, parts = Formulas.StarCost(id, star)
			t.check(money > last and money % 1 == 0, ("%s: o degrau %d custa mais que o anterior (%s)"):format(id, star, Format.Short(money)))
			last = money
			t.eq(parts, 2 * (star - 1) * w.Index, id .. ": as peças do " .. star)
			if star <= 3 then
				t.eq(money, math.floor(base * 0.2 * (star - 1) + 0.5), id .. ": o " .. star .. " não muda de preço")
				t.check(math.abs(force - w.Damage * (1 + 0.15 * (star - 1))) < 1e-9, id .. ": nem de força")
			else
				local minute = Config.Farm.Income[Book.Ores[star].From] * 60
				t.check(money >= minute * 3.9, ("%s: o %d vale pelo menos quatro minutos da máquina do minério"):format(id, star))
				t.check(money <= math.max(minute * 15.8, base * 0.2 * (star - 1)), ("%s: e no máximo quinze"):format(id))
			end
		end
		t.check(math.abs(strong - w.Damage * 1.6) < 1e-9, id .. ": no Diamante bate 1,6 vezes a força da Madeira")
		t.eq(Formulas.WeaponDamage(id, 99), strong, id .. ": e nenhum save torto passa disso")
	end
	local soco, bazuca = Formulas.StarCost("Soco", 8), Formulas.StarCost("BazucaGrana", 8)
	t.check(soco > 1e17 and bazuca > soco * 3 and bazuca < 1e18, "o último degrau é nos quadrilhões: " .. Format.Short(soco) .. " a " .. Format.Short(bazuca))
	for star = 4, 8 do
		for i = 2, #ids do
			t.check(Formulas.StarCost(ids[i], star) >= Formulas.StarCost(ids[i - 1], star), "a arma mais forte nunca custa menos no degrau " .. star)
		end
	end

	-- a briga -------------------------------------------------------------------------------------------------------------------------------
	local function hits(id, star, life, kind)
		return math.ceil(life / Combat.Damage(id, star, false, kind or "guard"))
	end
	local breath = Config.Upgrades.Stamina.Base
	for _, id in ids do
		for star = 1, 8 do
			t.check(hits(id, star, breath, "player") >= 2, ("%s no degrau %d: ninguém cai com um acerto só"):format(id, star))
		end
		-- o novato ainda briga com o rico: de um degrau 1 para o 8 são no máximo dois acertos a menos nas armas fortes, e nunca menos da metade
		t.check(hits(id, 8, breath, "player") >= hits(id, 1, breath, "player") / 2, id .. ": no 8 não precisa de menos da metade dos acertos")
	end
	-- o policial do Centro Financeiro, o segurança da Joalheria e o Cavaleiro da casa: nem com a mais forte no Diamante caem de uma vez
	for name, life in { policial = Config.Police.Health[6], seguranca = Config.Guards.Joalheria.Health, cavaleiro = Config.Guards.CasaCavaleiro.Health, trovao = Config.Guards.CasaTrovao.Health } do
		for _, id in ids do
			t.check(hits(id, 8, life) >= 2, id .. " no 8 não derruba de uma vez: " .. name)
		end
	end
	-- as armas subiram em 29/12 ("melhorar a força das armas, principalmente a primeira"). Como era: o dano na estrela 1, e a vida do outro lado
	local WAS = { Soco = 5, Chinelo = 8, TacoMadeira = 15, PeDeCabra = 22, Estilingue = 18, TacoAluminio = 40, Pistola = 35 }
	local COP = { [2] = 32, [3] = 44, [4] = 60, [5] = 80, [6] = 100 }
	local HOME = { Soco = 2, Chinelo = 2, TacoMadeira = 3, PeDeCabra = 4, Estilingue = 5, TacoAluminio = 6, Pistola = 6 } -- a primeira zona com polícia em que cada uma briga
	t.eq(hits("Soco", 1, breath, "player"), 8, "oito socos derrubam um novato (eram vinte)")
	for id, before in WAS do
		local def = Config.Weapons[id]
		t.check(def.Damage > before, id .. ": bate mais do que antes")
		local zone = HOME[id]
		t.check(hits(id, 1, Config.Police.Health[zone]) <= math.ceil(COP[zone] / before), ("%s: o policial da zona %d não pede mais pancadas que antes"):format(id, zone))
		for star = 1, 8 do -- o portão é o de sempre, em qualquer degrau
			local gate = before * (if id == "PeDeCabra" then 3 else 1) * (1 + 0.15 * (math.min(star, 3) - 1))
			t.check(math.abs(Combat.Damage(id, star, false, "gate") / Formulas.StarWait(star) - gate) < 1e-9, id .. ": o portão não fica mais fácil no degrau " .. star)
		end
	end
	-- cada arma nova é melhor por segundo, ou faz o que a de antes não faz (de longe, em volta, prende, em leque, estoura)
	local function rate(id)
		local w = Config.Weapons[id]
		return w.Damage / (w.Cooldown + (if w.Magazine then w.Reload / w.Magazine else 0))
	end
	local best, trick = 0, { Estilingue = "Range", LancaRede = "Root", EscopetaEspuma = "Spread", BazucaGrana = "Radius" }
	for _, id in ids do
		t.check(rate(id) > best or Config.Weapons[id][trick[id] or "?"] ~= nil, ("%s: %.1f por segundo, contra %.1f"):format(id, rate(id), best))
		best = math.max(best, rate(id))
	end
	-- o carro-forte e o DELEGADO ROBÔ: sozinho, com qualquer arma e em qualquer degrau, ou trocando de arma no meio, ninguém os derruba mais rápido que o melhor de antes (a
	-- estrela 3 batendo sem parar)
	local Truck, Robo = t.require(SHARED .. "ArmoredRules"), t.require(SHARED .. "RoboRules")
	local function alone(list, star)
		local run = Truck.New(0)
		run.Phase, run.Since = "parked", 0
		local ready, now = {}, 0
		while now < 200 do
			now += 0.05
			for _, id in list do
				if now >= (ready[id] or 0) then
					ready[id] = now + Formulas.WeaponWait(id, star)
					local _, broke = Truck.Strike(run, 1, id, Combat.Damage(id, star, false, "truck"), now, Formulas.StarWait(star))
					if broke then
						return now
					end
					break -- uma mão só: uma pancada por vez
				end
			end
		end
		return now
	end
	local floor = math.huge
	for id in WAS do
		floor = math.min(floor, alone({ id }, 3))
	end
	for _, id in ids do
		t.check(alone({ id }, 8) >= floor - 1.5, ("%s no 8, sozinho: %.1f s, o melhor de antes %.1f s"):format(id, alone({ id }, 8), floor))
	end
	local juggling = alone({ "BazucaGrana", "LancaRede", "EscopetaEspuma", "TacoAluminio", "PeDeCabra", "Pistola", "Soco" }, 8)
	t.check(juggling >= floor - 1.5, ("trocando de arma a cada pancada: %.1f s"):format(juggling))
	t.check(Robo.Strike ~= nil, "o ROBÔ usa a mesma conta")

	-- e a rede prende sem prender para sempre: solta antes de a próxima ficar pronta, e quem saiu fica livre por mais tempo do que ficou preso
	local net = Config.Weapons.LancaRede
	t.check(net.Root == 2 and net.Free == 8 and net.Cooldown == 6, "prende 2 s, livre por 8 s, uma a cada 6 s")
	t.check(net.Root < net.Cooldown and net.Free >= net.Root * 4, "ninguém fica preso sem conseguir jogar")
	Book.Open = open
end
