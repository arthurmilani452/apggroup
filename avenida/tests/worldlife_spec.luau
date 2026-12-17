-- Vida no mapa (Task 21): as contas puras do WorldLife (StarterPlayerScripts) no Shared/WorldLifeRules: a lista de imagens
-- dos telões, o "<rótulo>:<número>" dos atributos, a imagem da vez, o sobe e desce e o giro do holograma, a varredura do
-- holofote, a noite, a distância e a rota fechada dos carros voadores.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WorldLifeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local W = Config.WorldLife
	local near = function(a, b, e)
		return math.abs(a - b) <= (e or 1e-6)
	end

	-- o Config
	t.eq(W.ScreenEvery, 3, "telão troca a cada 3 s")
	t.check(W.Range > 200 and W.Range < 1000, "o alcance da câmera")
	t.check(W.Sky.Tilt > 0 and W.Sky.Tilt < 45, "o feixe sobe perto da vertical")
	t.check(W.Sky.Night > W.Sky.Day, "mais forte à noite")

	-- a lista do atributo Screens
	local list = R.List("tela_1,tela_3, tela_5 ,,")
	t.eq(#list, 3, "três imagens")
	t.eq(list[1], "tela_1", "primeira")
	t.eq(list[3], "tela_5", "sem espaço")
	t.eq(#R.List(""), 0, "vazio")
	t.eq(#R.List(nil), 0, "sem atributo")
	t.eq(#R.List(42), 0, "atributo que não é texto")

	-- "<rótulo>:<número>"
	local label, value = R.LabelValue("Holo:0.6")
	t.eq(label, "Holo", "rótulo")
	t.check(near(value :: number, 0.6), "número")
	label, value = R.LabelValue("Holo:8")
	t.eq(label, "Holo", "rótulo do Spin")
	t.eq(value, 8, "rpm")
	label, value = R.LabelValue("Holo")
	t.eq(label, "Holo", "só o rótulo")
	t.eq(value, nil, "sem número")
	label, value = R.LabelValue(true)
	t.eq(label, nil, "atributo errado")

	-- a imagem da vez: troca a cada `every` s e volta ao começo
	t.eq(R.ScreenIndex(0, 3, 3, 0), 1, "começa na primeira")
	t.eq(R.ScreenIndex(2.99, 3, 3, 0), 1, "ainda a primeira")
	t.eq(R.ScreenIndex(3, 3, 3, 0), 2, "troca em 3 s")
	t.eq(R.ScreenIndex(8.9, 3, 3, 0), 3, "a terceira")
	t.eq(R.ScreenIndex(9, 3, 3, 0), 1, "volta ao começo")
	t.eq(R.ScreenIndex(0, 3, 3, 1), 2, "o telão vizinho começa em outra")
	t.eq(R.ScreenIndex(5, 0, 3, 0), 0, "sem imagem")
	t.eq(R.ScreenIndex(-1, 3, 3, 0), 1, "antes de começar")

	-- o holograma sobe e desce `amp` e gira no rpm
	t.check(near(R.Hover(0, 0.6, 4, 0), 0), "começa no meio")
	t.check(near(R.Hover(1, 0.6, 4, 0), 0.6), "em cima a um quarto do período")
	t.check(near(R.Hover(3, 0.6, 4, 0), -0.6), "embaixo a três quartos")
	local worst = 0
	for i = 0, 400 do
		worst = math.max(worst, math.abs(R.Hover(i * 0.037, 0.6, 4, 1.3)))
	end
	t.check(worst <= 0.6 + 1e-9, "nunca passa da altura")
	t.check(near(R.SpinAngle(60, 8), 8 * 2 * math.pi), "8 voltas por minuto")
	t.check(near(R.SpinAngle(0, 8), 0), "parado no começo")

	-- o holofote varre de um lado para o outro em volta do ângulo de saída
	t.check(near(R.SkyYaw(0, 90, 55, 14), math.rad(90)), "começa no ângulo de saída")
	local lo, hi = math.huge, -math.huge
	for i = 0, 700 do
		local a = R.SkyYaw(i * 0.05, 90, 55, 14)
		lo, hi = math.min(lo, a), math.max(hi, a)
	end
	t.check(near(lo, math.rad(35), 1e-3) and near(hi, math.rad(145), 1e-3), "vai até 55 graus de cada lado")
	local x, y, z = R.SkyDir(0, 20)
	t.check(near(x, 0) and near(y, math.cos(math.rad(20))) and near(z, -math.sin(math.rad(20))), "para -Z, inclinado")
	x, y, z = R.SkyDir(math.rad(90), 20)
	t.check(near(x, -math.sin(math.rad(20))) and near(z, 0, 1e-9), "girado 90 graus em volta do Y vai para -X")
	for i = 0, 36 do
		local dx, dy, dz = R.SkyDir(math.rad(i * 10), 18)
		t.check(near(dx * dx + dy * dy + dz * dz, 1, 1e-9) and dy > 0.9, "unitário e para cima")
	end

	-- a noite: 0 de dia, 1 de noite, e no fim de tarde da Cidade Neon (18,5 h) já forte
	t.eq(R.Night(12), 0, "meio-dia")
	t.eq(R.Night(0), 1, "meia-noite")
	t.eq(R.Night(23), 1, "noite")
	t.check(R.Night(18.5) >= 0.5, "fim de tarde da Cidade Neon")
	t.check(R.Night(17) < R.Night(18) and R.Night(18) <= R.Night(19), "escurece aos poucos")
	t.check(R.Night(6.5) < R.Night(5.5), "amanhece")

	-- perto da câmera
	t.check(R.Near(3, 4, 0, 5), "na borda")
	t.check(not R.Near(300, 0, 400, 450), "longe")

	-- a rota fechada dos carros voadores
	local pts = { { 0, 40, 0 }, { 100, 40, 0 }, { 100, 40, 50 }, { 0, 40, 50 } }
	local total = R.RouteLength(pts)
	t.check(near(total, 300), "o laço: 100 + 50 + 100 + 50")
	local px, py, pz = R.Route(pts, 0)
	t.check(near(px, 0) and near(py, 40) and near(pz, 0), "começa no P1")
	px, py, pz = R.Route(pts, 100)
	t.check(near(px, 100) and near(pz, 0), "passa no P2")
	px, py, pz = R.Route(pts, 150)
	t.check(near(px, 100) and near(pz, 50), "passa no P3")
	px, py, pz = R.Route(pts, total)
	t.check(near(px, 0) and near(pz, 0), "fecha no P1")
	px, py, pz = R.Route(pts, total + 100)
	t.check(near(px, 100) and near(pz, 0), "dá a volta de novo")
	local qx, qy, qz = R.Route(pts, -50)
	px, py, pz = R.Route(pts, 250)
	t.check(near(px, qx) and near(py, qy) and near(pz, qz), "distância negativa dá a volta para trás")
	local _, _, _, tx, ty, tz = R.Route(pts, 50)
	t.check(near(tx * tx + ty * ty + tz * tz, 1, 1e-9) and tx > 0.9, "a direção na primeira reta, para +X")
	local ax, ay, az = R.Route(pts, 0)
	for i = 1, 600 do
		local bx, by, bz = R.Route(pts, i * 0.5)
		local step = math.sqrt((bx - ax) ^ 2 + (by - ay) ^ 2 + (bz - az) ^ 2)
		t.check(step < 2, "anda sem pular")
		ax, ay, az = bx, by, bz
	end
	t.eq(R.RouteLength({ { 1, 2, 3 } }), 0, "um ponto só não é rota")

	-- portais das zonas (Task 25): os brilhos sobem e a transparência pulsa
	local P = W.Portal
	t.eq(P.Alpha, 0.6, "a transparência do portal é a do mapa")
	t.check(P.Amp > 0 and P.Amp < 0.3, "pulso pequeno")
	t.check(P.Period > 0 and P.Speed > 0 and P.Tile > 0, "Config do portal")
	t.eq(R.PortalOffset(0, 2.5, 8), 0, "começa em 0")
	t.check(near(R.PortalOffset(2, 2.5, 8), 5), "sobe com a velocidade")
	t.check(near(R.PortalOffset(4, 2.5, 8), 2), "dá a volta no ladrilho")
	for i = 0, 200 do
		local o = R.PortalOffset(i * 0.37, P.Speed, P.Tile)
		t.check(o >= 0 and o < P.Tile, "o deslocamento fica dentro de um ladrilho")
		local a = R.PortalAlpha(i * 0.37, P.Alpha, P.Amp, P.Period, 3)
		t.check(a >= P.Alpha - P.Amp - 1e-9 and a <= P.Alpha + P.Amp + 1e-9, "pulsa em volta da base")
	end
	t.check(near(R.PortalAlpha(0, 0.6, 0.1, 4, 0), 0.6), "sem fase, começa na base")
	t.check(near(R.PortalAlpha(1, 0.6, 0.1, 4, 0), 0.7), "um quarto do período: no topo do pulso")
	t.eq(R.PortalAlpha(0, 0.95, 0.3, 4, math.pi / 2), 1, "nunca passa de 1")
	t.eq(R.PortalAlpha(0, 0.05, 0.3, 4, -math.pi / 2), 0, "nunca fica abaixo de 0")
end
