-- Shared/HudLayout: em cada tela, com e sem coisa no meio de baixo, nada fica em cima de nada, nada sai da tela e o meio fica livre
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local UI = Config.UI
	local L, S, W, E = UI.Hud, UI.Scale, UI.Weapons, UI.Escape

	local SCREENS = {
		{ "celular", 750, 381, true }, { "celular pequeno", 667, 375, true }, { "celular comprido", 812, 375, true }, { "android", 640, 360, true }, { "android comprido", 800, 360, true }, { "iphone", 832, 440, true }, { "celular em pé", 390, 844, true }, { "celular estreito", 360, 640, true },
		{ "tablet", 1180, 820, true }, { "tablet grande", 1375, 1032, true }, { "tablet em pé", 820, 1180, true },
		{ "pc", 1280, 720, false }, { "notebook", 1366, 657, false }, { "janela pequena", 800, 450, false }, { "tv", 1920, 1080, false }, { "console na tv", 1920, 1080, false, true }, { "tela larga", 2560, 1080, false },
	}

	local function hit(a, b): boolean
		return a.X < b.X + b.W - 0.5 and b.X < a.X + a.W - 0.5 and a.Y < b.Y + b.H - 0.5 and b.Y < a.Y + a.H - 0.5
	end

	for _, view in SCREENS do
		local name, w, h, touch = view[1], view[2], view[3], view[4]
		local k = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max)
		local small = math.min(w, h) <= E.SmallScreen
		local slot = HudLayout.Slot(touch, k)
		if touch then
			t.check(slot * k >= W.TouchPx, name .. ": o dedo acerta a arma")
		end
		-- o que está no meio de baixo: nada, o cinto (com a bolsinha de um, dois ou três tipos de decodificador), a bolsinha sozinha ou a barra da esteira
		local docks: { { any } } = { { "nada", 0, 0 }, { "esteira", Config.FX.Treadmill.Bar.W, Config.FX.Treadmill.Bar.H } }
		for _, q in { { 10, 0 }, { 10, 1 }, { 10, 3 }, { 7, 0 }, { 7, 1 }, { 7, 3 }, { 2, 3 }, { 0, 3 } } do
			local empty: any = { W = w, H = h, Touch = touch, Scale = k, Inset = UI.TopInset, Dock = 0, DockW = 0 }
			-- as dez armas: o que não cabe no cinto vai para a outra página, e a seta toma o último lugar
			local spots = q[1]
			if q[1] > 0 then
				local first, last, paged = HudLayout.Page(empty, q[1], 1)
				spots = last - first + (if paged then 2 else 1)
				local each, met = last - first + 1, {}
				for i = 1, q[1] do
					local a, b, more = HudLayout.Page(empty, q[1], i)
					t.check(a <= i and i <= b and a >= 1 and b <= q[1] and b - a + 1 == each and more == paged, name .. ": a arma " .. i .. " está no cinto, e ele fica sempre cheio")
					met[a] = true
				end
				local pages = 0
				for _ in met do
					pages += 1
				end
				t.check(pages <= 3 and (paged or pages == 1) and (paged or each == q[1]), name .. ": " .. q[1] .. " armas em " .. pages .. " páginas")
			end
			local wide, pouch = HudLayout.Belt(empty, spots, q[2])
			local label = q[1] .. " armas e " .. q[2] .. " decodificadores"
			t.eq(pouch ~= nil, q[2] > 0, name .. " com " .. label .. ": a bolsinha só existe com algum")
			if pouch then
				t.check(pouch.Kinds >= 1 and pouch.Kinds <= q[2], name .. " com " .. label .. ": mostra pelo menos o melhor")
				t.check(pouch.W * k >= (if touch then 44 else 36), name .. " com " .. label .. ": a bolsinha dá para ver")
			end
			table.insert(docks, { label, wide, slot + W.Rise, pouch })
		end
		for _, dock in docks do
			local where = name .. " com " .. dock[1]
			local screen: any = { W = w, H = h, Touch = touch, Scale = k, Inset = UI.TopInset, Dock = dock[3], DockW = dock[2], Pouch = dock[4] }
			local cut = { 0, 0 } -- no console, o que a TV pode cortar de cada lado
			if view[5] then
				cut = { w * HudLayout.Tv, h * HudLayout.Tv }
				screen.Edge = cut
				local safe = { HudLayout.Of(screen).Row, HudLayout.Of(screen).Stats, HudLayout.EscapeRect(screen, 3), HudLayout.Race(screen) }
				if dock[3] > 0 and dock[2] > 0 then
					table.insert(safe, HudLayout.Of(screen).Dock)
				end
				for i, r in safe do
					t.check(r.X >= cut[1] and r.Y >= cut[2] and r.X + r.W <= w - cut[1] and r.Y + r.H <= h - cut[2], where .. ": a peça " .. i .. " fica longe da beirada")
				end
				t.check(HudLayout.Of(screen).CenterTop >= cut[2] and HudLayout.RaceWatch(screen) >= cut[2], where .. ": o alto também")
			end
			local at = HudLayout.Of(screen)
			local rects: { [string]: any } = { Botoes = at.Row, Stats = at.Stats, Breath = at.Breath, Tokens = at.Tokens }
			if dock[3] > 0 and dock[2] > 0 then
				rects.Dock = at.Dock
			end
			if dock[4] and dock[4].Up then
				rects.Pouch = at.Pouch
			elseif dock[4] then -- no fim do cinto, dentro dele
				t.check(at.Pouch.X >= at.Dock.X - 0.5 and math.abs(at.Pouch.X + at.Pouch.W - at.Dock.X - at.Dock.W) < 0.5 and at.Pouch.Y >= at.Dock.Y, where .. ": a bolsinha no fim do cinto")
			end
			rects.Escape = HudLayout.EscapeRect(screen, 3)
			t.check(not touch or math.min(rects.Escape.W, rects.Escape.H) >= 44, name .. ": o dedo acerta os botões da fuga")
			-- os dois botões: quadrados iguais, um do lado do outro, em cima da velocidade; pequenos, e o dedo acerta
			t.check(at.Menu.W == at.Menu.H and at.Store.W == at.Menu.W and at.Store.H == at.Menu.H and at.Store.Y == at.Menu.Y, where .. ": os dois botões iguais, na mesma linha")
			t.check(at.Menu.X == at.Stats.X and at.Store.X - at.Menu.X - at.Menu.W >= 6 and at.Store.X + at.Store.W <= at.Row.X + at.Row.W, where .. ": um do lado do outro, com um vão")
			t.check(at.Menu.W >= 44 and at.Menu.W <= (if small and touch then 46 else 56 * math.max(1, k)), where .. ": botão de " .. at.Menu.W .. " px")
			t.check(at.Word >= 11 and at.Menu.Y + at.Menu.H < at.Row.Y + at.Row.H, where .. ": o nome embaixo dá para ler (" .. at.Word .. " px)")
			t.check(at.Stats.Y - at.Row.Y - at.Row.H >= 0 and at.Stats.Y - at.Row.Y - at.Row.H < 4, where .. ": a velocidade e o dinheiro logo embaixo")
			if touch then
				-- os do Roblox: o direcional parado e o pulo (o TouchJump e o DynamicThumbstick do PlayerModule)
				rects.Stick = if small then { X = 29, Y = h - 93, W = 74, H = 74 } else { X = 58, Y = h - 186, W = 148, H = 148 }
				rects.Jump = if small then { X = w - 95, Y = h - 90, W = 70, H = 70 } else { X = w - 170, Y = h - 210, W = 120, H = 120 }
				rects.Attack = HudLayout.Attack(screen)
			end
			local names = {}
			for id, r in rects do
				table.insert(names, id)
				t.check(r.X >= 0 and r.Y >= 0 and r.X + r.W <= w + 0.5 and r.Y + r.H <= h + 0.5, ("%s: %s dentro da tela (%d,%d %dx%d)"):format(where, id, r.X, r.Y, r.W, r.H))
			end
			table.sort(names)
			if touch and rects.Pouch then -- os dois são da mesma mão: um vão de 3 pontos, para o dedo e para o olho (a conferência no Roblox arredonda para fora)
				local p = rects.Pouch
				t.check(not hit(rects.Attack, { X = p.X - 3, Y = p.Y - 3, W = p.W + 6, H = p.H + 6 }), where .. ": o botão de bater encosta na bolsinha")
			end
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
			t.check(at.Row.Y >= UI.TopInset, where .. ": os botões embaixo da barra do Roblox")
			t.check(at.Row.Y > at.CenterTop + 60 * k, where .. ": o recado do alto não encosta nos botões")
		end
	end

	-- o que o dono pediu: no celular, os dois botões com a velocidade e o dinheiro cabem em 110 x 105 pontos; no computador e no tablet, botões de 52 a 56
	for _, q in { { 812, 375 }, { 667, 375 }, { 740, 360 }, { 844, 390 }, { 640, 360 } } do
		local at = HudLayout.Of({ W = q[1], H = q[2], Touch = true, Scale = S.Min, Inset = UI.TopInset, Dock = 0, DockW = 0 })
		local wide, tall = math.max(at.Row.W, at.Stats.W), at.Stats.Y + at.Stats.H - at.Row.Y
		t.check(wide <= 110 and tall <= 105, ("o grupo da esquerda em %d x %d: %d x %d"):format(q[1], q[2], wide, tall))
		t.check(at.Row.X + wide < q[1] * 0.2, "e deixa a tela livre em " .. q[1])
	end
	for _, q in { { 1280, 720, false }, { 1024, 768, true }, { 1366, 657, false } } do
		local at = HudLayout.Of({ W = q[1], H = q[2], Touch = q[3], Scale = math.min(q[1] / S.RefW, q[2] / S.RefH, S.Max), Inset = UI.TopInset, Dock = 0, DockW = 0 })
		t.check(at.Menu.W >= 52 and at.Menu.W <= 58, ("o botão em %d x %d: %d"):format(q[1], q[2], at.Menu.W))
	end

	local pc = { W = 1280, H = 720, Touch = false, Scale = 1, Inset = 58, Dock = 0, DockW = 0 }
	local at = HudLayout.Of(pc)
	t.check(at.Stats.X <= 12 and at.Stats.Y + at.Stats.H >= 700, "no computador o dinheiro fica no canto de baixo")
	t.check(at.Row.Y > 58 + 200, "o canto de cima fica para o bate-papo")
	local phone = HudLayout.Of({ W = 750, H = 381, Touch = true, Scale = 0.55, Inset = 58, Dock = 0, DockW = 0 })
	t.check(phone.Stats.X <= 12 and phone.Stats.Y > 381 * 0.6 and phone.Stats.Y + phone.Stats.H <= 381 - 93, "no celular o dinheiro fica no canto de baixo à esquerda, em cima do direcional")
	t.check(phone.Row.X <= 12 and phone.Row.X + phone.Row.W < 750 * 0.16 and phone.Row.Y > 58 + 100, "os botões na altura do dedo, e o canto de cima vazio")
	t.check(HudLayout.Stacked(phone) == false and HudLayout.Stacked(pc) == false, "os botões não tomam mais a lateral: quem pergunta (o quadro dos jogos da esteira) sabe")
	-- o menor celular deitado (320 px de altura): a velocidade e o dinheiro ficam onde estavam, e os botões ainda cabem embaixo da barra do Roblox
	local low = HudLayout.Of({ W = 568, H = 320, Touch = true, Scale = 0.55, Inset = 58, Dock = 0, DockW = 0 })
	t.check(low.Stats.H == L.Touch.StatsH * 0.55 and low.Stats.Y + low.Stats.H == 320 - L.Stick.Small, "a velocidade e o dinheiro continuam no lugar deles")
	t.check(low.Row.Y >= 58 + 60, "e os botões cabem")
	t.eq(HudLayout.DockWidth(0, false, 1), 0, "sem arma não tem barra")
	t.eq((HudLayout.Belt(pc, 0, 0)), 0, "nem bolsinha, sem decodificador")
	-- um tipo só ocupa o lugar de uma arma; sem espaço no cinto ela mostra menos tipos, mas nunca some
	local one, single = HudLayout.Belt(pc, 3, 1)
	t.check(single ~= nil and single.W == W.Slot and one == HudLayout.DockWidth(4, false, 1), "um tipo: o lugar de uma arma")
	local _, tight = HudLayout.Belt({ W = 667, H = 375, Touch = true, Scale = 0.55, Inset = 58, Dock = 0, DockW = 0 }, 7, 3)
	t.check(tight ~= nil and tight.Kinds >= 1, "no celular pequeno com sete armas ela ainda aparece")

	-- o cartãozinho do lado esquerdo do boneco (a nota, a oferta, os do amanhã), no celular deitado: longe do meio, e dos dois botões quando dá
	for _, q in { { 812, 375 }, { 740, 360 }, { 667, 375 }, { 640, 360 }, { 568, 320 } } do
		local s = { W = q[1], H = q[2], Touch = true, Scale = S.Min, Inset = UI.TopInset, Dock = 0, DockW = 0 }
		local place = HudLayout.Of(s)
		for _, wide in { 100, 188, 234, 251 } do
			local x = HudLayout.Beside(s, wide, 62)
			t.check(x + wide <= q[1] / 2 - L.Near * S.Min + 0.01, ("o cartão de %d em %d fica fora do meio"):format(wide, q[1]))
			local clear = x >= place.Row.X + place.Row.W and x >= place.Stats.X + place.Stats.W
			local room = q[1] / 2 - L.Near * S.Min - math.max(place.Row.X + place.Row.W, place.Stats.X + place.Stats.W)
			t.check(clear or wide + L.Gap * S.Min > room, ("e só pisa neles se não couber do lado: %d em %d"):format(wide, q[1]))
		end
	end
	t.check(HudLayout.Hit({ X = 0, Y = 0, W = 10, H = 10 }, { X = 9, Y = 9, W = 5, H = 5 }) and not HudLayout.Hit({ X = 0, Y = 0, W = 10, H = 10 }, { X = 10, Y = 0, W = 5, H = 5 }), "um lugar pisa no outro")

	-- o cinto das armas: cada uma ligada tem o seu jeito na alça, e guardada não sobe mais que a placa da escolhida (0,63 = meia diagonal do desenho)
	for id, weapon in Config.Weapons do
		if weapon.Enabled then
			local hang = W.Hang[id]
			t.check(hang ~= nil and #hang == 3, id .. ": tem o lugar dela no cinto")
			t.check(hang ~= nil and (hang[3] - 0.63) * W.Slot >= -(W.Rise + (W.Grow - 1) * W.Slot) - 1, id .. ": guardada, não passa da escolhida")
		end
	end
end
