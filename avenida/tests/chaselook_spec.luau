-- A tela de quem é perseguido (Shared/ChaseLook): a tensão, a batida, a beirada e o lado de onde ele vem
return function(t)
	local L = t.require("ReplicatedStorage/Shared/ChaseLook")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local S = Config.Police.Screen

	-- a tensão
	t.eq(L.Tension(nil), 0, "sem ninguém atrás, nada")
	t.eq(L.Tension(S.Far + 5), 0, "longe, nada")
	t.eq(L.Tension(S.Close - 3), 1, "colado, tudo")
	-- o policial mais rápido leva 2 s para vir de Far até a pessoa, e quem já leva o cassetete vê a tela inteira batendo
	t.check(S.Far >= 2 * Config.Police.Speed[5] and S.Far < Config.Police.ChaseRadius and S.Close > Config.Police.Reach, "a tela avisa a tempo, e tudo aceso antes do cassetete")
	local last = -1
	for d = 60, 0, -3 do
		local now = L.Tension(d)
		t.check(now >= last and now >= 0 and now <= 1, "quanto mais perto, mais tensa (" .. d .. ")")
		last = now
	end

	-- sobe e desce inteira em Ease s, sem passar do ponto
	local v = 0
	for _ = 1, 60 do
		v = L.Ease(v, 1, S.Ease / 40)
	end
	t.eq(v, 1, "sobe até o fim e para")
	t.check(math.abs(L.Ease(1, 0, S.Ease / 2) - 0.5) < 1e-6, "na metade do tempo, metade")
	t.eq(L.Ease(0.4, 0.4, 1), 0.4, "parada fica parada")
	t.eq(L.Ease(0.2, 0, 99), 0, "um quadro longo não passa do zero")

	-- a batida: mais perto, mais rápida; cada lado da tela acende uma vez a cada duas batidas e nunca chega a 3 vezes por segundo
	t.check(L.Beat(1, false) < L.Beat(0, false), "perto, o coração corre")
	for _, low in { false, true } do
		for k = 0, 10 do
			local flashes = 1 / (2 * L.Beat(k / 10, low))
			t.check(flashes < 3, "cada lado pisca menos de 3 vezes por segundo (" .. string.format("%.2f", flashes) .. ")")
		end
	end
	t.check(L.Beat(1, true) > L.Beat(1, false), "nos gráficos leves, mais calma")
	t.eq(L.Pulse(0), 0, "a batida começa apagada")
	t.check(L.Pulse(0.12) > 0.99 and L.Pulse(0.999) < 0.01, "sobe depressa e acaba apagada")

	-- a beirada: nunca some com alguém perto, nunca tapa a tela
	t.eq(L.Edge(0, 1, false), 1, "sem tensão, invisível")
	for _, low in { false, true } do
		for k = 1, 10 do
			for _, p in { 0, 0.5, 1 } do
				local e = L.Edge(k / 10, p, low)
				t.check(e >= S.Bright - 1e-6 and e < 1, "a beirada fica entre o pico e o nada")
			end
		end
	end
	t.check(L.Edge(1, 1, false) < L.Edge(1, 0, false), "na batida ela acende")
	t.check(L.Edge(1, 1, false) < L.Edge(0.2, 1, false), "mais perto, mais forte")
	t.check(L.Edge(1, 1, true) > L.Edge(1, 1, false), "nos gráficos leves, mais fraca")
	t.eq(L.Edge(1, nil, false), S.Still, "no menos movimento, parada")

	-- de que lado: câmera olhando para +X (o lado direito é +Z)
	local function side(dx, dz)
		return (L.Angle(dx, dz, 1, 0) + 360) % 360
	end
	t.check(math.abs(side(10, 0)) < 1e-6, "na frente")
	t.check(math.abs(side(0, 10) - 90) < 1e-6, "à direita")
	t.check(math.abs(side(-10, 0) - 180) < 1e-6, "atrás")
	t.check(math.abs(side(0, -10) - 270) < 1e-6, "à esquerda")
	-- a mesma coisa com a câmera virada para -Z (a direita é +X)
	t.check(math.abs((L.Angle(5, 0, 0, -1) + 360) % 360 - 90) < 1e-6, "vale para qualquer câmera")

	-- a sirene, em cada tela: inteira dentro dela, fora do personagem e do que mora na tela, embaixo do cartão da rota, com a fala ao lado
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local A = S.Arrow
	for _, v in {
		{ "celular", 750, 381, true }, { "celular pequeno", 667, 375, true }, { "iphone", 832, 440, true }, { "em pé", 390, 844, true }, { "estreito", 360, 640, true },
		{ "tablet", 1180, 820, true }, { "tablet em pé", 820, 1180, true }, { "computador", 1280, 720, false }, { "janela pequena", 800, 450, false }, { "tv", 1920, 1080, false },
	} do
		local name, w, h = v[1], v[2], v[3]
		local scale = math.clamp(math.min(w / 1280, h / 720), 0.55, 1.25)
		local screen = { W = w, H = h, Touch = v[4], Scale = scale, Inset = Config.UI.TopInset, Menu = 3, Small = 2, Dock = 0, DockW = 0 }
		local at = HudLayout.Of(screen)
		local half = A.Size * scale / 2
		local homes = { botoes = at.Menu, dinheiro = at.Stats, fuga = HudLayout.EscapeRect(screen, 3) }
		for a = 40, 320, 5 do -- na frente dele o policial aparece na tela: a sirene não existe
			local x, y = L.Place(a, screen)
			local where = name .. " " .. a
			t.check(x - half >= 0 and x + half <= w and y - half >= at.CenterTop + A.Card * scale - 0.5 and y + half * A.Tip <= h, "dentro da tela e embaixo do cartão da rota (" .. where .. ")")
			t.check(math.abs(x - w / 2) > half + 14 * scale or math.abs(y - h / 2) > half + 30 * scale, "fora do personagem (" .. where .. ")")
			for what, r in homes do
				t.check(x + half <= r.X or x - half >= r.X + r.W or y + half <= r.Y or y - half >= r.Y + r.H, ("fora de %s (%s: %d,%d)"):format(what, where, x, y))
			end
		end
		local bx, by = L.Place(180, screen)
		t.check(math.abs(bx - w / 2) < 4 and by > h * 0.58, "atrás = embaixo (" .. name .. ")")
		t.check((L.Place(90, screen)) > w * 0.6 and (L.Place(270, screen)) < w * 0.4, "os lados (" .. name .. ")")
	end
end
