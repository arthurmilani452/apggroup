-- A oferta na hora certa (Shared/OfferRules): respiro, vezes por item, o que já tem, e nunca na hora errada
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local R = t.require("ReplicatedStorage/Shared/OfferRules")
	local S = Config.Store
	local O = S.Offer

	local function copy(value: any): any
		if type(value) ~= "table" then
			return value
		end
		local out = {}
		for k, v in value do
			out[k] = copy(v)
		end
		return out
	end

	-- uma loja de mentira, com número em tudo
	local function open(): any
		local cfg = copy(S)
		local id = 100
		for _, item in cfg.Items do
			if item.Kind == "Pass" or item.Kind == "Product" then
				id += 1
				item.Id = id
			end
		end
		return cfg
	end

	-- com os itens novos sem ID, a oferta só fala do que existe
	do
		local memory = R.New(0)
		local S = open()
		for key, item in S.Items do
			if (item.Kind == "Pass" or item.Kind == "Product") and key ~= "Vip" and key ~= "Skate" and key ~= "Party" then
				item.Id = 0
			end
		end
		t.eq(R.Pick(S, memory, {}, "Delivery", 5000), "Vip", "com os itens novos sem ID, a oferta só fala do que existe")
		t.eq(R.Pick(S, memory, {}, "Tread", 5000), nil, "com os itens novos sem ID, a oferta só fala do que existe")
		t.eq(R.Pick(S, memory, {}, "Home", 5000), "Party", "com os itens novos sem ID, a oferta só fala do que existe")
		t.eq(R.Pick(S, memory, { Vip = true }, "Delivery", 5000), nil, "com os itens novos sem ID, a oferta só fala do que existe")
	end

	-- nada no começo do jogo e uma a cada cinco minutos
	do
		local cfg, memory = open(), R.New(1000)
		t.check(O.Every >= 300, "o respiro é de pelo menos 5 minutos")
		t.eq(R.Pick(cfg, memory, {}, "Delivery", 1000 + O.First - 1), nil, "nada no começo do jogo e uma a cada cinco minutos")
		t.eq(R.Pick(cfg, memory, {}, "Delivery", 1000 + O.First), "Money", "nada no começo do jogo e uma a cada cinco minutos")
		R.Show(memory, "Money", 1000 + O.First)
		t.eq(R.Pick(cfg, memory, {}, "Tread", 1000 + O.First + O.Every - 1), nil, "nada no começo do jogo e uma a cada cinco minutos")
		t.eq(R.Pick(cfg, memory, {}, "Tread", 1000 + O.First + O.Every), "Train", "nada no começo do jogo e uma a cada cinco minutos")
	end

	-- o mesmo item aparece no máximo PerItem vezes, e reveza com os outros da mesma hora
	do
		local cfg, memory, now = open(), R.New(0), 10000
		local seen = {}
		for _ = 1, 40 do
			now += O.Every
			local key = R.Pick(cfg, memory, {}, "Home", now)
			if key then
				seen[key] = (seen[key] or 0) + 1
				R.Show(memory, key, now)
			end
		end
		for _, key in O.Moments.Home do
			t.eq(seen[key], O.PerItem, key)
		end
	end

	-- quem já tem não vê de novo; o que se gasta continua valendo
	do
		local cfg, memory = open(), R.New(0)
		t.eq(R.Pick(cfg, memory, { Money = true, Money4 = true }, "Delivery", 9000), "Vip", "quem já tem não vê de novo; o que se gasta continua valendo")
		t.eq(R.Pick(cfg, memory, { Money = true, Money4 = true, Vip = true }, "Delivery", 9000), nil, "quem já tem não vê de novo; o que se gasta continua valendo")
		t.eq(R.Wants(cfg, { Turbo = true }, "Turbo"), true, "quem já tem não vê de novo; o que se gasta continua valendo")
		t.eq(R.Wants(cfg, { Ninja = true, Rabiola = true, Pombo = true }, "Kit"), false, "quem já tem não vê de novo; o que se gasta continua valendo") -- já tem tudo o que vem no kit
		t.eq(R.Wants(cfg, { Vovo = true, Ninja = true }, "Outfits"), true, "quem já tem não vê de novo; o que se gasta continua valendo")
		t.eq(R.Wants(cfg, { Vovo = true, Ninja = true, Caramelo = true }, "Outfits"), false, "quem já tem não vê de novo; o que se gasta continua valendo")
		t.eq(R.Pick(cfg, memory, {}, "Home", 9000, { Kit = true, Turbo = true }), "Outfits", "quem já tem não vê de novo; o que se gasta continua valendo")
	end

	-- o 4x: só para quem já tem o 2x, na mesma hora, com o mesmo respiro
	do
		local cfg, memory = open(), R.New(0)
		for _, x in { { "Money", "Money4", "Delivery" }, { "Train", "Train4", "Tread" } } do
			local two, four, moment = x[1], x[2], x[3]
			t.eq(R.Wants(cfg, {}, four), false, four .. " para quem não tem o 2x: nunca")
			t.eq(R.Wants(cfg, { [two] = true }, four), true, four .. " para quem tem o 2x")
			t.eq(R.Wants(cfg, { [two] = true, [four] = true }, four) or R.Wants(cfg, { [four] = true }, two), false, "quem tem o 4x não vê mais nenhum dos dois")
			t.eq(R.Pick(cfg, memory, {}, moment, 9000), two, "primeiro o 2x")
			t.eq(R.Pick(cfg, memory, { [two] = true }, moment, 9000), four, "depois o 4x")
			local shown = R.New(0)
			R.Show(shown, four, 9000)
			t.eq(R.Pick(cfg, shown, { [two] = true }, moment, 9000 + O.Every - 1), nil, "o respiro é o de sempre")
			local waiting = open()
			waiting.Items[four].Id = 0
			t.eq(R.Pick(waiting, R.New(0), { [two] = true }, moment, 9000), if moment == "Delivery" then "Vip" else nil, "sem número, a oferta não fala do 4x")
		end
		t.eq(O.Every .. "," .. O.First .. "," .. O.PerItem, "300,330,2", "os respiros não mudaram")
	end

	-- entrega boa: acima da média das outras, depois das primeiras
	do
		local cfg, memory = open(), R.New(0)
		for _ = 1, O.Deliveries do
			t.eq(R.Delivered(cfg, memory, 1000), false, "entrega boa: acima da média das outras, depois das primeiras")
		end
		t.eq(R.Delivered(cfg, memory, 1000), false, "entrega boa: acima da média das outras, depois das primeiras")
		t.eq(R.Delivered(cfg, memory, 1000 * O.Rich), true, "entrega boa: acima da média das outras, depois das primeiras")
		for _, bad in { 0, -5, 0 / 0, "mil" } do
			t.eq(R.Delivered(cfg, memory, bad), false, "entrega boa: acima da média das outras, depois das primeiras")
		end
		t.eq(memory.Count, O.Deliveries + 2, "entrega boa: acima da média das outras, depois das primeiras")
	end

	-- nunca em perseguição, com o malote, caído, escondido, em cena, com painel aberto, com festa ou prêmio na tela ou no tutorial
	do
		t.eq(R.Calm({}), true, "nunca em perseguição, com o malote, caído, escondido, em cena, com painel aberto ou no tutorial")
		for _, name in { "Chased", "Carrying", "Knocked", "Hidden", "Scene", "Panel", "Prize", "Tutorial", "Dead" } do
			t.eq(R.Calm({ [name] = true }), false, name)
		end
	end

	-- provar a dança do VIP vende o VIP; o resto vende a si mesmo
	do
		t.eq(R.For(S, "Dono"), "Vip", "provar a dança do VIP vende o VIP; o resto vende a si mesmo")
		t.eq(R.For(S, "Pombo"), "Pombo", "provar a dança do VIP vende o VIP; o resto vende a si mesmo")
		t.eq(R.For(S, "Caramelo"), "Caramelo", "provar a dança do VIP vende o VIP; o resto vende a si mesmo")
	end

	-- o lugar do cartão: em tela nenhuma ele, o X ou o "não mostrar mais hoje" ficam em cima de um botão, do dinheiro ou do cartão da rota
	do
		local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
		local U = Config.UI
		local L, E, C = U.Offer, U.Escape, Config.Route.Card
		local function box(q: any): { number }
			return { q.X, q.Y, q.X + q.W, q.Y + q.H }
		end
		local screens = {
			{ 812, 375, true }, { 750, 381, true }, { 667, 375, true }, { 740, 360, true }, { 640, 360, true }, { 844, 390, true }, { 932, 430, true }, { 390, 844, true }, { 360, 740, true }, { 430, 932, true },
			{ 1024, 768, true }, { 1375, 1032, true }, { 768, 1024, true }, { 1280, 720, false }, { 1366, 768, false }, { 1920, 1080, false },
		}
		for _, q in screens do
			local w, h, touch = q[1], q[2], q[3]
			local k = math.clamp(math.min(w / U.Scale.RefW, h / U.Scale.RefH), U.Scale.Min, U.Scale.Max)
			local s = { W = w, H = h, Touch = touch, Scale = k, Inset = U.TopInset, Dock = HudLayout.Slot(touch, k), DockW = HudLayout.DockWidth(6, touch, k) }
			local at = HudLayout.Of(s)
			local taken = {
				botoes = box(at.Row), armas = box(at.Dock),
				-- o canto de baixo: o dinheiro na linha toda e, em cima dele, a velocidade (o tênis e o número), mais curta
				dinheiro = { at.Stats.X, at.Stats.Y + at.Stats.H - (if touch then U.Hud.Touch.MoneyH else U.Hud.MoneyH) * k, at.Stats.X + at.Stats.W, at.Stats.Y + at.Stats.H },
				velocidade = { at.Stats.X, at.Stats.Y, at.Stats.X + 130 * k, at.Stats.Y + at.Stats.H / 2 },
				rota = { w / 2 - C.W * k / 2, at.CenterTop, w / 2 + C.W * k / 2, at.CenterTop + C.H * k },
			}
			if touch then
				taken.atacar = box(HudLayout.Attack(s))
			end
			local right, low, tall = HudLayout.Escape(s)
			local b = k * (if touch then E.TouchMul else 1)
			local long, side = (E.Size * 3 + E.Gap * 2) * b, E.Size * b
			taken.fuga = { w - right - (if tall then side else long), h - low - (if tall then long else side), w - right, h - low }
			for _, height in { L.H, L.TryH } do
				local x, y = R.Spot(s, height)
				local card = { x - L.W * k, y - height * k / 2, x, y + height * k / 2 + 14 * k }
				local cross = { x - (8 + L.Close / 2) * k, card[2] + (8 - L.Close / 2) * k, x + (L.Close / 2 - 8) * k, card[2] + (8 + L.Close / 2) * k }
				local mine = { card, cross }
				if height == L.H then
					local mid = x - L.W * k / 2
					local under = y + height * k / 2 + L.HideY * k
					table.insert(mine, { mid - L.HideW * k / 2, under, mid + L.HideW * k / 2, under + L.HideH * k })
				end
				local name = w .. " x " .. h .. " (" .. height .. ")"
				t.check(card[1] >= 0 and x + (U.Offer.Cross / 2 - 8) * k <= w and L.Close * k >= 45, "o cartão cabe inteiro em " .. name)
				t.check(x < w / 2 or card[1] > w * 0.45 or w < h, "o meio da tela fica livre em " .. name)
				for i, m in mine do
					for what, z in taken do
						t.check(not (m[1] < z[3] and z[1] < m[3] and m[2] < z[4] and z[2] < m[4]), "a oferta (" .. i .. ") em cima de " .. what .. " em " .. name)
					end
				end
			end
		end
	end

	-- cada oferta tem a frase nas duas línguas, e nada de arma, escudo ou sorteio
	do
		for moment, keys in O.Moments do
			for _, key in keys do
				for _, lang in { "pt", "en" } do
					t.check(type(Strings[lang]["OFFER_" .. key]) == "string", moment .. " " .. key .. " " .. lang)
					t.check(type(Strings[lang]["STORE_" .. key .. "_WHAT"]) == "string", key .. " " .. lang)
				end
			end
		end
		for key, item in S.Items do
			t.check(item.Damage == nil and item.Shield == nil and item.Chance == nil, key)
		end
	end
end
