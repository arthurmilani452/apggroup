-- Roubar vale mais que ficar parado (dono, 29/12: melhorias na economia): o caixa da melhor loja ao alcance, do nível 3 ao 10 da base, contra a máquina.
-- As contas usam as lojas, a máquina e a velocidade de verdade; a esteira e a zona de cada nível vêm do simulador de horas (conta nossa, não medida com gente)
return function(t)
	local function shared(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, LevelRules, Formulas = shared("Config"), shared("LevelRules"), shared("Formulas")
	local ShopBook, SpeedGate, Treadmill = shared("ShopBook"), shared("SpeedGate"), shared("TreadmillRules")

	-- LEAST = a parte da máquina que o caixa tem de render por minuto. Metade: a máquina não para enquanto a pessoa rouba, então quem joga ganha pelo menos uma
	-- vez e meia o que ganha quem espera em casa, só com os caixas (a vitrine paga mais: um item Raro é uma vez e meia o caixa, e um Épico, quatro). Mais que isso
	-- pede um Posto que encosta na lojinha da zona 4, ou adianta o nível 10 mais do que se combinou (8 minutos)
	local LEAST = 0.5
	-- nível da base = { nível da esteira, zona } de quem acabou de chegar nele (no 3, o de quem já treinou o que o Quiosque pede)
	local WHO = { [3] = { 5, 2 }, [4] = { 8, 2 }, [5] = { 15, 2 }, [6] = { 20, 3 }, [7] = { 33, 3 }, [8] = { 41, 4 }, [9] = { 48, 5 }, [10] = { 52, 5 } }
	local HOME, OTHER = 175, 6 -- da base até o começo da avenida, com a volta da calçada (studs); entrar, virar e entregar (s)

	local function perMinute(level: number, id: string): number
		local shop, belt = ShopBook.Find(id), WHO[level][1]
		local kmh = SpeedGate.Kmh({ Treadmill = { Level = belt }, Farm = level })
		t.check(SpeedGate.May(id, kmh), id .. ": quem está no nível " .. level .. " já corre o que ela pede")
		local legs, far = Treadmill.Speed(belt) + LevelRules.Legs(level), HOME + shop.Start
		return shop.Money * LevelRules.Loot(level) / (far / legs + shop.Hold * SpeedGate.Times(id, kmh) + OTHER + far / (legs * Config.Carry.SpeedMult)) * 60
	end

	local big: { [number]: string } = {} -- a loja grande de cada zona
	for id, shop in Config.Shops do
		if shop.Enabled then
			big[shop.Zone] = id
		end
	end
	for level = 3, 10 do
		local id, machine = big[WHO[level][2]], Formulas.FarmIncome(level) * 60
		local share = perMinute(level, id) / machine
		t.check(share >= LEAST, string.format("nível %d: o caixa de %s rende %.2f da máquina, e não pelo menos %.1f", level, id, share, LEAST))
		t.check(share <= 2, string.format("nível %d: nem faz da máquina um enfeite (%.2f)", level, share))
	end

	-- a escada: loja por loja, a zona seguinte paga sempre mais que a anterior (o Museu também; o Banco é a parte)
	local low, high = {}, {}
	local function add(zone: number, money: number)
		low[zone], high[zone] = math.min(low[zone] or math.huge, money), math.max(high[zone] or 0, money)
	end
	for _, id in ShopBook.Ids() do
		local shop = ShopBook.Find(id)
		add(shop.Zone, shop.Money)
	end
	local museum = Config.BigHeists.MuseuSol
	add(museum.Zone, museum.Money)
	for zone = 2, Config.Map.ActiveZones do
		t.check(low[zone] >= 1.2 * high[zone - 1], string.format("a mais fraca da zona %d ($%d) paga mais que a melhor da %d ($%d)", zone, low[zone], zone - 1, high[zone - 1]))
	end
	t.check(museum.Money > Config.SmallShops.Brinquedos.Money and museum.Money < Config.Shops.Posto.Money, "o Museu fica entre a lojinha e o Posto da zona dele")
	for zone, id in big do
		t.eq(Config.Trophies.Prize[zone], Config.Shops[id].Money, "a prateleira completa paga o caixa da loja grande da zona " .. zone)
	end

	-- o começo continua na ordem (o nível 2 vem de presente, e o Chinelo custa o mesmo que ele): o Chinelo, os níveis 2 e 3 e só então o Taco; e a arma da zona seguinte nunca sai com três ou quatro malotes
	local W, first, second, third = Config.Weapons, Config.Shops.Pastelaria.Money, Config.Shops.Quiosque.Money, Config.Shops.Posto.Money
	t.check(Formulas.FarmCost(2) <= W.Chinelo.Price and W.Chinelo.Price < Formulas.FarmCost(3) and Formulas.FarmCost(3) < Formulas.FarmCost(4) and Formulas.FarmCost(4) < W.TacoMadeira.Price, "a ordem do que se compra")
	t.check(first < W.Chinelo.Price and second >= Formulas.FarmCost(3), "um Quiosque já paga o nível 3")
	t.check(second < Formulas.FarmCost(4) / 2, "e o 4 ainda pede mais de dois")
	t.check(W.TacoMadeira.Price / second > 5, "o Taco: mais de cinco Quiosques")
	t.check(W.PeDeCabra.Price / third > 7, "o Pé de Cabra: mais de sete Postos (e a planta)")
end
