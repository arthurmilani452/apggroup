-- O caminho até o alvo (RouteRules): sai da loja pela porta, segue a avenida, contorna a praça e entra na base pela frente
return function(t)
	local R = t.require("ReplicatedStorage/Shared/RouteRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HB = t.require("ReplicatedStorage/Shared/HeistBook")
	local C = Config.Route
	local function p(x, z)
		return { X = x, Z = z }
	end
	local function plot(angle)
		local a = math.rad(angle)
		return p(Config.Map.PlotRadius * math.cos(a), Config.Map.PlotRadius * math.sin(a))
	end
	local function near(a, b, gap)
		t.check(math.abs(a - b) <= gap, a .. " longe de " .. b)
	end
	local shops = {}
	for _, h in HB.List() do
		table.insert(shops, h)
	end
	local doors = R.Doors()
	t.eq(#doors, #shops, "uma porta por golpe")

	-- as pontas do caminho são sempre onde o jogador está e o alvo; nenhum ponto repetido
	local places = {}
	for _, angle in Config.Map.PlotAngles do
		table.insert(places, plot(angle))
	end
	for _, h in shops do
		table.insert(places, h.At)
	end
	local counter = p(-16.3, -70.85) -- o balcão do Ferro-Velho, na vaga dele (o PromptPoint do mapa: tests/test_praca_nova.py confere)
	table.insert(places, counter)
	table.insert(places, p(300, 0)) -- no meio da rua
	local buildings = { Shop = 24, Depth = 100 }
	for i, from in places do
		for j, to in places do
			if i ~= j then
				local path = R.Path(from, to, doors)
				t.check(#path >= 2, "caminho com começo e fim")
				t.check(path[1].X == from.X and path[1].Z == from.Z and path[#path].X == to.X and path[#path].Z == to.Z, "as pontas")
				local length = R.Length(path)
				local straight = math.sqrt((from.X - to.X) ^ 2 + (from.Z - to.Z) ^ 2)
				t.check(length <= straight * 2.2 + 90, "volta grande demais: " .. i .. " para " .. j .. " (" .. math.floor(length) .. " contra " .. math.floor(straight) .. ")")
				-- fora do trecho de entrada e saída, ninguém passa por dentro de um prédio da avenida
				for d = 0, length, 2 do
					local x, z = R.At(path, d)
					if x > C.AvenueX + 1 and math.abs(z) > C.Lane + 1 then
						local near = math.min(math.sqrt((x - from.X) ^ 2 + (z - from.Z) ^ 2), math.sqrt((x - to.X) ^ 2 + (z - to.Z) ^ 2))
						t.check(near <= math.max(math.abs(from.Z), math.abs(to.Z)) + buildings.Shop, "atravessa a quadra em " .. math.floor(x) .. ", " .. math.floor(z))
					end
				end
			end
		end
	end

	-- da base de trás até a Pastelaria: contorna a praça e segue a rua
	local path = R.Path(plot(180), HB.Find("Pastelaria").At, doors)
	local mouth = false
	for _, q in path do
		mouth = mouth or q.X == C.AvenueX
		if q.X < C.AvenueX and q ~= path[1] then
			t.check(math.sqrt(q.X ^ 2 + q.Z ^ 2) >= C.Ring - 1, "passa por cima do chafariz")
		end
	end
	t.check(mouth, "entra na avenida pela boca dela")

	-- até o balcão do Ferro-Velho: de todas as bases, de onde se nasce e da avenida a seta chega pela frente dele, sem passar por dentro do ônibus nem do
	-- chafariz, e quem mora ali do lado não dá a volta na praça
	local bus = { X0 = counter.X - 9.6, X1 = counter.X + 9.7, Z0 = counter.Z - 10.5, Z1 = counter.Z - 2.5 }
	local starts = { p(0, 28), p(60, 0), p(300, 0) }
	for _, angle in Config.Map.PlotAngles do
		table.insert(starts, plot(angle))
	end
	for i, from in starts do
		for _, way in { R.Path(from, counter, doors), R.Path(counter, from, doors) } do
			for d = 0, R.Length(way), 1 do
				local x, z = R.At(way, d)
				t.check(x < bus.X0 or x > bus.X1 or z < bus.Z0 or z > bus.Z1, "a seta não atravessa o ônibus: " .. i)
				t.check(math.sqrt(x * x + z * z) >= 11.5, "nem o chafariz: " .. i)
			end
		end
	end
	for _, angle in { 240, 270 } do
		local from = plot(angle)
		local length = R.Length(R.Path(from, counter, doors))
		t.check(length <= 140, "da base ali do lado, " .. math.floor(length) .. " studs")
	end

	-- o Museu fica de um lado da rua e o Posto do outro, quase em frente: cada um sai pela própria porta
	t.eq(R.Path(p(695, -56), p(100, 0), doors)[2].X, 680)
	t.eq(R.Path(p(695, 56), p(100, 0), doors)[2].X, 715)
	-- na calçada, encostado na vitrine, a seta não manda voltar para a porta
	t.eq(R.Path(p(170, 34), p(60, 0), doors)[2].X, 60)

	-- um prédio de canto (o Banco Cofrão), virado na rua: de lá de dentro sai primeiro pela porta dele, e de fora vai reto da calçada até ela
	local k = math.sqrt(0.5)
	local gate = { X = 1152, Z = -68, Out = { X = -k, Z = k }, Half = 42, Depth = 66 }
	local corner = { X = gate.X, Z = -C.Lane, Gate = gate }
	local function inside(u, w) -- um ponto do quadro do prédio: u para a direita da porta, w para dentro
		return p(gate.X - k * u + k * w, gate.Z - k * u - k * w)
	end
	for _, spot in { { 0, 50 }, { -34, 14 }, { 18, 60 }, { -18, 60 }, { 20, 8 } } do
		local away = R.Path(inside(spot[1], spot[2]), p(60, 0), { corner })
		t.check(away[2].X == gate.X and away[2].Z == gate.Z, "sai pela porta da frente")
		t.check(away[3].X == gate.X and away[3].Z == -C.Lane, "e segue até a calçada")
	end
	local plaza = inside(33, -17) -- onde o tubo cospe
	t.eq(R.Path(plaza, p(60, 0), { corner })[2].Z, -C.Lane, "da praça, direto para a calçada")
	local come = R.Path(p(400, 0), gate, { corner })
	t.check(#come == 3 and come[2].X == gate.X and come[2].Z == -C.Lane, "chega pela calçada")
	local visit = R.Path(p(400, 0), inside(0, 27), { corner })
	t.check(visit[2].Z == -C.Lane and visit[3].X == gate.X and visit[3].Z == gate.Z and #visit == 4, "e entra pela porta")

	-- dentro da mesma loja: direto ao caixa
	local direct = R.Path(p(188, 51), p(195, 63), doors)
	t.eq(#direct, 2)
	-- de uma loja para a vizinha: sai pela porta
	local out = R.Path(p(210, 71), HB.Find("Quiosque").At, doors)
	t.eq(out[2].X, 195, "sai pela porta da Pastelaria")
	t.eq(out[2].Z, C.Lane)

	-- andar no caminho
	local x, z, ux, uz = R.At({ p(0, 0), p(10, 0), p(10, 10) }, 15)
	t.eq(x, 10)
	t.eq(z, 5)
	t.eq(ux, 0)
	t.eq(uz, 1)
	t.eq((R.At({ p(0, 0), p(10, 0) }, 11)), nil, "passou do fim")
	t.eq(R.Length({ p(0, 0) }), 0)
	t.eq(R.Meters(0), 1, "nunca mostra zero")
	t.eq(R.Meters(100), 28)

	-- a agulha: 0 = em frente, 90 = à direita (olhando para -Z, a direita é +X)
	near(R.Needle(0, -1, 0, -1), 0, 1e-6)
	near(R.Needle(0, -1, 1, 0), 90, 1e-6)
	near(R.Needle(0, -1, -1, 0), -90, 1e-6)
	near(math.abs(R.Needle(0, -1, 0, 1)), 180, 1e-6)

	-- o que a rota mostra: o malote manda; o tutorial tem as setas dele
	t.eq(R.Goal({ Tutorial = 3, Carrying = 60, Mark = "Posto" }), nil)
	t.eq(R.Goal({ Tutorial = 6, Carrying = 0 }), nil)
	t.eq(R.Goal({ Tutorial = 6, Carrying = 0, Mark = "Posto" }), "Posto")
	t.eq(R.Goal({ Tutorial = 6, Carrying = 60, Mark = "Posto" }), "Base", "com o malote na mão, só a base")
	t.eq(R.Goal({ Tutorial = nil, Carrying = 60 }), nil, "sem o State ainda não mostra nada")

	-- para que lado a câmera olha quando a lição devolve o controle (Look): o caminho uns passos à frente, não o alvo em linha reta (há prédio no meio)
	local E = C.Eye
	local shop = Config.Shops.Pastelaria
	local till = p(shop.Start + C.ShopX, shop.Side * (C.ShopZ - Config.Start.Born.Back))
	for _, angle in Config.Map.PlotAngles do
		local ux, uz = R.Look(R.Path(till, plot(angle), R.AllDoors()), E.Ahead)
		t.check(ux and math.abs(ux * ux + uz * uz - 1) < 1e-6, "uma direção")
		t.check(uz * shop.Side < -0.7, "do caixa, para a porta da rua: nunca para o balcão, nem para a parede do lado")
	end
	t.eq(R.Look({ p(0, 0), p(E.Least - 1, 0) }, E.Ahead), nil, "já está lá: a câmera fica como está")
	local ux, uz = R.Look({ p(0, 0), p(0, E.Least + 1) }, E.Ahead)
	t.check(ux == 0 and uz == 1, "mais perto que Ahead: olha o próprio alvo")
	t.check(E.Pitch > 0 and E.Pitch < 30 and E.Wide > 20 and E.Wide < 90 and E.Time <= 0.7, "devagar o bastante para não enjoar, e sem demorar")
	t.check(E.Wait > Config.Start.Gift.Wait + 0.3, "a festa da base começa antes: a câmera não vira duas vezes")
end
