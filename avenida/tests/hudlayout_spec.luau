-- Shared/HudLayout: em cada tela, com e sem coisa no meio de baixo, nada fica em cima de nada, nada sai da tela e o meio fica livre
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local UI = Config.UI
	local L, S, W, E = UI.Hud, UI.Scale, UI.Weapons, UI.Escape

	local SCREENS = {
		{ "celular", 750, 381, true }, { "celular pequeno", 667, 375, true }, { "celular comprido", 812, 375, true }, { "android", 640, 360, true }, { "android comprido", 800, 360, true }, { "iphone", 832, 440, true }, { "celular em pé", 390, 844, true }, { "celular estreito", 360, 640, true },
		{ "tablet", 1180, 820, true }, { "tablet grande", 1375, 1032, true }, { "tablet em pé", 820, 1180, true },
		{ "pc", 1280, 720, false }, { "notebook", 1366, 657, false }, { "janela pequena", 800, 450, false }, { "tv", 1920, 1080, false }, { "tela larga", 2560, 1080, false },
	}

	local function hit(a, b): boolean
		return a.X < b.X + b.W - 0.5 and b.X < a.X + a.W - 0.5 and a.Y < b.Y + b.H - 0.5 and b.Y < a.Y + a.H - 0.5
	end

	local function P(touch: boolean): any
		return if touch then UI.NextPrize.Touch else UI.NextPrize
	end

	for _, view in SCREENS do
		local name, w, h, touch = view[1], view[2], view[3], view[4]
		local k = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max)
		local slot = HudLayout.Slot(touch, k)
		if touch then
			t.check(slot * k >= W.TouchPx, name .. ": o dedo acerta a arma")
		end
		local docks = { { "nada", 0, 0 }, { "armas", HudLayout.DockWidth(7, touch, k), slot + W.Rise }, { "esteira", Config.FX.Treadmill.Bar.W, Config.FX.Treadmill.Bar.H } }
		for _, dock in docks do
			local where = name .. " com " .. dock[1]
			local screen = { W = w, H = h, Touch = touch, Scale = k, Inset = UI.TopInset, Menu = 3, Small = 3, Dock = dock[3], DockW = dock[2] }
			local at = HudLayout.Of(screen)
			local rects = { Menu = at.Menu, Stats = at.Stats, Breath = at.Breath, Tokens = at.Tokens }
			-- o lugar do amigo, do lado do dinheiro, no mais longe que ele vai: o dinheiro mais comprido cede Room para ele (Hud.Beside). Só com a barra da
			-- esteira, que é comprida, ele pode sair
			t.check(at.Friend ~= nil or dock[1] == "esteira", where .. ": o amigo cabe do lado do dinheiro")
			if at.Friend then
				rects.Friend = at.Friend
				rects.Stats = { X = at.Stats.X, Y = at.Stats.Y, W = at.Stats.W - L.Friend.Room * k, H = at.Stats.H }
				t.check(not touch or math.min(at.Friend.W, at.Friend.H) >= 40, where .. ": o dedo acerta o amigo (" .. at.Friend.W .. "x" .. at.Friend.H .. ")")
			end
			if dock[3] > 0 then
				rects.Dock = at.Dock
			end
			rects.Escape = HudLayout.EscapeRect(screen, 3)
			t.check(not touch or math.min(rects.Escape.W, rects.Escape.H) >= 44, name .. ": o dedo acerta os botões da fuga")
			-- a linha do próximo prêmio, no maior tamanho dela, é a terceira do canto: em cima da velocidade, que não sai do lugar (na esteira ela some)
			local prize, money = at.Prize, if touch then L.Touch else L
			-- (só no menor celular, em pé e com as armas, ela entraria no meio da tela: aí ela não aparece)
			t.eq(prize ~= nil, name ~= "celular estreito" or dock[1] == "nada", where .. ": a linha do prêmio cabe")
			if prize and dock[1] ~= "esteira" then
				rects.Prize = prize
				t.check(prize.Y + prize.H <= at.Stats.Y and at.Stats.Y - prize.Y - prize.H < 6, where .. ": a linha do prêmio encostada na velocidade")
				t.check(P(touch).Text < money.SpeedH and P(touch).Text < money.MoneyH * 0.6, where .. ": menor que a velocidade e que o dinheiro")
				t.check(P(touch).Text * k >= 12, where .. ": a letra dá para ler (" .. P(touch).Text * k .. " px)")
				t.check(prize.W <= math.max(w * 0.33, 260 * k / S.Min), where .. ": não atravessa a tela (" .. prize.W .. ")")
				-- onde se toca nela, quando está pronta: no celular passa dela, para o dedo acertar, e não pega o que também se toca nem o dinheiro
				local more = P(touch).Tap
				local tap = { X = prize.X, Y = prize.Y - more[1] * k, W = prize.W, H = prize.H + (more[1] + more[2]) * k }
				t.check(not touch or tap.H >= 44, where .. ": o dedo acerta a linha do prêmio (" .. tap.H .. " px)")
				rects.Tap = tap
			end
			if touch then
				-- os do Roblox: o direcional parado e o pulo (o TouchJump e o DynamicThumbstick do PlayerModule)
				local small = math.min(w, h) <= E.SmallScreen
				rects.Stick = if small then { X = 29, Y = h - 93, W = 74, H = 74 } else { X = 58, Y = h - 186, W = 148, H = 148 }
				rects.Jump = if small then { X = w - 95, Y = h - 90, W = 70, H = 70 } else { X = w - 170, Y = h - 210, W = 120, H = 120 }
				rects.Attack = HudLayout.Attack(screen)
			end
			local tap = rects.Tap
			rects.Tap = nil
			for _, id in { "Menu", "Dock", "Stick", "Jump", "Attack", "Escape" } do -- o que também se toca
				t.check(rects[id] == nil or tap == nil or not hit(tap, rects[id]), where .. ": o toque da linha do prêmio não pega o de " .. id)
			end
			t.check(tap == nil or tap.Y + tap.H <= at.Stats.Y + (money.StatsH - money.MoneyH) * k, where .. ": nem o dinheiro")
			local names = {}
			for id, r in rects do
				table.insert(names, id)
				t.check(r.X >= 0 and r.Y >= 0 and r.X + r.W <= w + 0.5 and r.Y + r.H <= h + 0.5, ("%s: %s dentro da tela (%d,%d %dx%d)"):format(where, id, r.X, r.Y, r.W, r.H))
			end
			table.sort(names)
			for i, a in names do
				for j = i + 1, #names do
					t.check(not hit(rects[a], rects[names[j]]), ("%s: %s em cima de %s"):format(where, a, names[j]))
				end
			end
			-- o meio é do jogo: o boneco e o que está logo na frente dele
			local half = math.max(w * 0.1, h * 0.07)
			local middle = { X = w / 2 - half, Y = h * 0.36, W = half * 2, H = h * 0.3 }
			for _, id in names do
				t.check(not hit(rects[id], middle), where .. ": " .. id .. " no meio da tela")
			end
			if touch then
				t.check(rects.Menu.Y >= UI.TopInset, where .. ": os botões embaixo da barra do Roblox")
				t.check(L.Col * k >= 45, where .. ": 45 px de um botão ao outro")
			end
			if h > w then
				t.check(at.CenterTop >= at.Menu.Y + at.Menu.H, where .. ": o recado do meio embaixo dos botões")
			end
		end
	end

	local pc = { W = 1280, H = 720, Touch = false, Scale = 1, Inset = 58, Menu = 3, Small = 3, Dock = 0, DockW = 0 }
	local at = HudLayout.Of(pc)
	t.eq(at.Stacked, true, "no computador os botões ficam em pé")
	t.check(at.Stats.X <= 12 and at.Stats.Y + at.Stats.H >= 700, "no computador o dinheiro fica no canto de baixo")
	t.check(at.Menu.Y > 58 + 200, "o canto de cima fica para o bate-papo")
	local phone = HudLayout.Of({ W = 750, H = 381, Touch = true, Scale = 0.55, Inset = 58, Menu = 3, Small = 3, Dock = 0, DockW = 0 })
	t.check(phone.Stats.X <= 12 and phone.Stats.Y > 381 * 0.6 and phone.Stats.Y + phone.Stats.H <= 381 - 93, "no celular o dinheiro fica no canto de baixo à esquerda, em cima do direcional")
	t.eq(phone.Stacked, true, "no celular deitado os botões ficam um embaixo do outro")
	t.check(phone.Menu.X <= 12 and phone.Menu.Y <= 58 + 8 and phone.Menu.X + phone.Menu.W < 750 * 0.16, "na lateral, logo embaixo da barra do Roblox")
	-- a tela em que não cabem as três linhas: quem não aparece é a do prêmio; a velocidade e o dinheiro ficam onde estavam
	local low = HudLayout.Of({ W = 568, H = 320, Touch = true, Scale = 0.55, Inset = 58, Menu = 3, Small = 3, Dock = 0, DockW = 0 })
	t.check(low.Prize == nil, "no celular de 320 px de altura a linha do prêmio não aparece")
	t.check(low.Stats.H == L.Touch.StatsH * 0.55 and low.Stats.Y + low.Stats.H == 320 - L.Stick.Small, "e a velocidade e o dinheiro continuam no lugar deles")
	t.eq(HudLayout.DockWidth(0, false, 1), 0, "sem arma não tem barra")

	-- o cinto das armas: cada uma ligada tem o seu jeito na alça, e guardada não sobe mais que a placa da escolhida (0,63 = meia diagonal do desenho)
	for id, weapon in Config.Weapons do
		if weapon.Enabled then
			local hang = W.Hang[id]
			t.check(hang ~= nil and #hang == 3, id .. ": tem o lugar dela no cinto")
			t.check(hang ~= nil and (hang[3] - 0.63) * W.Slot >= -(W.Rise + (W.Grow - 1) * W.Slot) - 1, id .. ": guardada, não passa da escolhida")
		end
	end
end
