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
	-- cada peça que gira sai de um ponto da volta; a que tem SpinPhase (as engrenagens que encaixam) sai do ponto que ela pede
	t.check(not near(R.SpinPhase(1, nil), R.SpinPhase(2, nil)), "vizinhas em pontos diferentes")
	t.eq(R.SpinPhase(1, 0), R.SpinPhase(7, 0), "a engrenagem não depende da vez dela na fila")
	t.eq(R.SpinPhase(7, 0), 0, "sai de como foi desenhada")
	t.check(near(R.SpinPhase(7, 90), math.pi / 2), "em graus")
	t.check(near(R.SpinPhase(3, "torto"), R.SpinPhase(3, nil)), "atributo errado: como as outras")
	t.check(near(R.SpinAngle(13, 2) * 15, R.SpinAngle(13, 3) * 10), "15 dentes a 2 rpm andam o mesmo que 10 a 3 rpm")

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

	---------------------------------------------------------------------
	-- Task 24: gaivotas, chafariz, neon piscando, bandeirinhas, barcos, marcos, relógio e a máquina de dinheiro
	---------------------------------------------------------------------

	-- "gráficos baixos": fica metade (uma em cada Every)
	t.eq(W.LowGfx.Every, 2, "metade com LowGfx")
	local shown = 0
	for i = 1, 6 do
		t.check(R.Shown(i, false, 2), "sem LowGfx aparece tudo")
		if R.Shown(i, true, 2) then
			shown += 1
		end
	end
	t.eq(shown, 3, "com LowGfx, 3 de 6")

	-- o sorteio fixo pela posição: de 0 a 1, o mesmo para a mesma posição, diferente com outra semente
	for i = 0, 200 do
		local h = R.Hash(i * 3.7, i * 0.9, -i * 2.3, 1)
		t.check(h >= 0 and h < 1, "hash entre 0 e 1")
	end
	t.eq(R.Hash(12.5, 3, -40, 1), R.Hash(12.5, 3, -40, 1), "a mesma posição dá o mesmo número")
	t.check(R.Hash(12.5, 3, -40, 1) ~= R.Hash(12.5, 3, -40, 2), "outra semente, outro número")

	-- relógio: os ponteiros com a hora do DayCycle, no sentido horário a partir das 12 (fração da volta x 2 pi)
	local hour, minute = R.ClockHands(12)
	t.check(near(hour, 0) and near(minute, 0), "meio-dia: os dois nas 12")
	hour, minute = R.ClockHands(15)
	t.check(near(hour, math.pi / 2) and near(minute, 0), "3 da tarde: o das horas nas 3")
	hour, minute = R.ClockHands(6.5)
	t.check(near(hour, 6.5 / 12 * 2 * math.pi) and near(minute, math.pi), "6 e meia: o dos minutos nas 6")
	hour, minute = R.ClockHands(0.25)
	t.check(near(hour, 0.25 / 12 * 2 * math.pi) and near(minute, math.pi / 2), "meia-noite e 15")
	local last = -1
	for i = 0, 119 do
		local h = R.ClockHands(i * 0.1)
		t.check(h > last and h < 2 * math.pi, "o das horas anda sempre para a frente em 12 h")
		last = h
	end
	t.check(W.Clock.Every > 0 and W.Clock.Every <= 1, "o relógio olha a hora pelo menos a cada segundo")

	-- barcos: sobem e descem ±0,15 stud (spec A.6c) e inclinam de leve
	local B = W.Bob
	t.eq(B.Amp, 0.15, "±0,15 stud")
	t.check(B.Roll > 0 and B.Roll <= 3 and B.Pitch > 0 and B.Pitch <= 3, "inclina de leve")
	local up, down = -math.huge, math.huge
	for i = 0, 2000 do
		local dy, roll, pitch = R.Bob(i * 0.031, 1.3, B)
		t.check(math.abs(dy) <= B.Amp + 1e-9, "nunca passa de 0,15")
		t.check(math.abs(roll) <= math.rad(B.Roll) + 1e-9 and math.abs(pitch) <= math.rad(B.Pitch) + 1e-9, "inclinação pequena")
		up, down = math.max(up, dy), math.min(down, dy)
	end
	t.check(up > 0.14 and down < -0.14, "sobe e desce de verdade")
	local a0 = R.Bob(5, 0, B)
	local a1 = R.Bob(5, 2, B)
	t.check(not near(a0, a1), "cada barco no seu tempo")

	-- bandeirinhas e varais: balançam até amp graus, com a onda do vento passando pelo mapa
	local S = W.Sway
	t.check(S.Period > 1 and S.Period < 8, "balanço devagar")
	local most = 0
	for i = 0, 2000 do
		local a = R.Sway(i * 0.023, 8, S.Period, 0.7)
		most = math.max(most, math.abs(a))
	end
	t.check(most <= math.rad(8) + 1e-9 and most > math.rad(8) * 0.6, "até 8 graus")
	t.check(near(R.Sway(3, 0, S.Period, 1), 0), "sem amplitude, parado")
	-- várias peças da mesma âncora (as entradas das zonas): "Rabo:14,Tenis:6"
	local pieces = R.LabelValues("Rabo:14, Tenis:6,Solto,Parado:0")
	t.eq(#pieces, 2, "só o que tem graus")
	t.eq(pieces[1].label .. pieces[1].value .. pieces[2].label .. pieces[2].value, "Rabo14Tenis6", "na ordem")
	t.eq(#R.LabelValues("Flag:10"), 1, "uma peça só continua valendo")
	t.eq(#R.LabelValues(6) + #R.LabelValues(nil), 0, "o número sozinho é o clone inteiro")
	local p1, p2 = R.WindPhase(100, 40, S.Wave), R.WindPhase(104, 40, S.Wave)
	t.check(math.abs(p1 - p2) < 0.3, "vizinhos balançam quase juntos")
	t.check(not near(R.WindPhase(0, 0, S.Wave), R.WindPhase(300, 0, S.Wave)), "longe, outro tempo")

	-- letreiros: pisca, falha ou corre, com tempos sorteados (Config.WorldLife.Blink)
	local K = W.Blink
	t.check(K.Period[1] > 0.2 and K.Period[2] > K.Period[1], "período sorteado")
	t.check(K.Duty[1] > 0.3 and K.Duty[2] < 1, "aceso mais da metade do tempo")
	t.check(K.Dim > 0 and K.Dim < 0.6, "apagado fica escuro")
	t.eq(R.BlinkPlan(0, 0.5, 0.5, K, "falha").mode, "falha", "o BlinkMode escolhe o jeito")
	t.eq(R.BlinkPlan(0, 0.5, 0.5, K, "xis").mode, R.BlinkPlan(0, 0.5, 0.5, K).mode, "jeito que não existe: vale o sorteio")
	local modes = {}
	for i = 0, 300 do
		local plan = R.BlinkPlan(R.Hash(i, 0, 0, 1), R.Hash(i, 0, 0, 2), R.Hash(i, 0, 0, 3), K)
		modes[plan.mode] = true
		t.check(plan.period >= K.Period[1] - 1e-9 and plan.period <= K.Period[2] + 1e-9, "período no intervalo")
		t.check(plan.duty >= K.Duty[1] - 1e-9 and plan.duty <= K.Duty[2] + 1e-9, "aceso no intervalo")
		t.check(plan.phase >= 0 and plan.phase < plan.period * K.FlickerEvery, "fase dentro do ciclo")
	end
	t.check(modes.pisca and modes.falha and modes.corre, "os três jeitos aparecem")
	local blink = { mode = "pisca", period = 2, duty = 0.7, phase = 0 }
	local lit = 0
	for i = 0, 999 do
		if R.BlinkLit(i * 0.002, blink, 1, 1) then
			lit += 1
		end
	end
	t.check(math.abs(lit / 1000 - 0.7) < 0.01, "pisca: aceso 70% do tempo")
	t.check(R.BlinkLit(0.1, blink, 1, 1) and not R.BlinkLit(1.6, blink, 1, 1), "aceso no começo, apagado no fim")
	local flicker = { mode = "falha", period = 2, duty = 0.7, phase = 0 }
	local on, offs = 0, 0
	for i = 0, 5999 do
		if R.BlinkLit(i * 0.001, flicker, 1, 1) then
			on += 1
		else
			offs += 1
		end
	end
	t.check(on / 6000 > 0.85 and offs > 0, "falha: quase sempre aceso, com umas piscadas")
	local chase = { mode = "corre", period = 1.2, duty = 0.7, phase = 0 }
	local everyOff = { false, false, false, false }
	for i = 0, 400 do
		local count = 0
		for k = 1, 4 do
			if R.BlinkLit(i * 0.01, chase, k, 4) then
				count += 1
			else
				everyOff[k] = true
			end
		end
		t.eq(count, 3, "corre com 4 peças: uma apagada andando")
	end
	t.check(everyOff[1] and everyOff[2] and everyOff[3] and everyOff[4], "a apagada passa por todas")
	for i = 0, 100 do
		local a, b = R.BlinkLit(i * 0.013, chase, 1, 2), R.BlinkLit(i * 0.013, chase, 2, 2)
		t.check(a ~= b, "corre com 2 peças: uma de cada vez")
		t.eq(R.BlinkLit(i * 0.013, chase, 1, 1), R.BlinkLit(i * 0.013, { mode = "pisca", period = 1.2, duty = 0.7, phase = 0 }, 1, 1),
			"corre com 1 peça é pisca")
	end

	-- chafariz: cada jato é um arco de água (alcance, subida acima da boca, queda do fim abaixo da boca) na gravidade g
	local F = W.Fountain
	t.check(F.Gravity > 5, "gravidade da água")
	for _, style in { "Esguicho", "Taca", "Cortina", "Bacia" } do
		local st = F.Styles[style]
		t.check(st ~= nil and st.Rate > 0 and st.Size > 0 and st.Beam >= 0, "estilo " .. style)
	end
	local g = F.Gravity
	for _, case in { { 4.2, 1.55, 0.2 }, { 1.7, 0.9, 2.5 }, { 1.1, 0, 5.9 }, { 0.5, 3.2, 0 } } do
		local reach, rise, drop = case[1], case[2], case[3]
		local vh, vy, T = R.Jet(reach, rise, drop, g)
		t.check(vh ~= nil and T ~= nil and vh > 0 and T > 0, "jato possível")
		local dh, dy = R.JetPoint(vh :: number, vy :: number, g, T :: number)
		t.check(near(dh, reach, 1e-6) and near(dy, -drop, 1e-6), "cai onde devia")
		local top = -math.huge
		for i = 0, 400 do
			local _, y = R.JetPoint(vh :: number, vy :: number, g, (T :: number) * i / 400)
			top = math.max(top, y)
		end
		t.check(near(top, rise, 1e-3), "sobe até a subida")
		-- o feixe (Beam) é uma Bézier cúbica: com os tamanhos de JetCurve ela é o próprio arco
		local c0, c1, endVy = R.JetCurve(vh :: number, vy :: number, g, T :: number)
		local s0 = math.sqrt(vh * vh + vy * vy)
		local s1 = math.sqrt(vh * vh + endVy * endVy)
		t.check(near(endVy, vy - g * T, 1e-9) and endVy < 0, "chega descendo")
		local P0 = { 0, 0 }
		local P3 = { reach, -drop }
		local P1 = { vh / s0 * c0, vy / s0 * c0 }
		local P2 = { P3[1] - vh / s1 * c1, P3[2] - endVy / s1 * c1 }
		for i = 0, 20 do
			local s = i / 20
			local u = 1 - s
			local bx = u ^ 3 * P0[1] + 3 * u * u * s * P1[1] + 3 * u * s * s * P2[1] + s ^ 3 * P3[1]
			local by = u ^ 3 * P0[2] + 3 * u * u * s * P1[2] + 3 * u * s * s * P2[2] + s ^ 3 * P3[2]
			local jx, jy = R.JetPoint(vh :: number, vy :: number, g, s * T)
			t.check(near(bx, jx, 1e-6) and near(by, jy, 1e-6), "o feixe segue o arco")
		end
	end
	t.eq(R.Jet(0, 1, 1, g), nil, "sem alcance não há jato")
	t.eq(R.Jet(1, 0, 0, g), nil, "sem subir nem cair não há arco")
	t.eq(R.Jet(1, 1, -2, g), nil, "não termina acima do alto do arco")
	t.eq(R.Jet(1, 1, 1, 0), nil, "sem gravidade")

	-- gaivotas: cada uma voa em círculo em volta do seu centro, sobe e desce, inclina para dentro da curva e bate as asas
	-- de vez em quando (no resto plana)
	local G = W.Gulls
	t.check(G.Radius[1] > 5 and G.Radius[2] > G.Radius[1], "raio da volta")
	t.check(G.Speed[1] > 2 and G.Speed[2] >= G.Speed[1], "velocidade")
	t.check(G.Bob > 0 and G.Flap > 0 and G.FlapShare > 0 and G.FlapShare < 1, "sobe e desce e bate as asas")
	local plans = {}
	for i = 1, 6 do
		local p = R.GullPlan(i, 6, G)
		table.insert(plans, p)
		t.check(p.r >= G.Radius[1] - 1e-9 and p.r <= G.Radius[2] + 1e-9, "raio no intervalo")
		local speed = math.abs(p.w) * p.r
		t.check(speed >= G.Speed[1] - 1e-9 and speed <= G.Speed[2] + 1e-9, "velocidade no intervalo")
		t.check(math.sqrt(p.cx * p.cx + p.cz * p.cz) <= G.Spread + 1e-9, "o centro perto do ponto")
		t.check(math.abs(p.h0) <= G.Height + 1e-9, "altura perto do ponto")
	end
	local dirs = {}
	for i = 1, 6 do
		dirs[plans[i].w > 0] = true
		for j = i + 1, 6 do
			t.check(not (near(plans[i].cx, plans[j].cx) and near(plans[i].cz, plans[j].cz)), "cada uma no seu círculo")
		end
	end
	t.check(dirs[true] and dirs[false], "umas giram para um lado e outras para o outro")
	for _, p in plans do
		local flapping, gliding = false, false
		for i = 0, 600 do
			local tt = i * 0.05
			local x, y, z, vx, vy, vz, bank = R.Gull(tt, p)
			t.check(near(math.sqrt((x - p.cx) ^ 2 + (z - p.cz) ^ 2), p.r, 1e-6), "no círculo")
			t.check(math.abs(y - p.h0) <= G.Bob + 1e-9, "sobe e desce até Bob")
			t.check(near((x - p.cx) * vx + (z - p.cz) * vz, 0, 1e-6), "voa na tangente")
			t.check(math.abs(vy) < math.sqrt(vx * vx + vz * vz), "voa mais para a frente que para cima")
			-- inclina para dentro: o "para cima" da gaivota (girado bank em volta da frente) aponta para o centro
			local hl = math.sqrt(vx * vx + vz * vz)
			local rx, rz = -vz / hl, vx / hl -- a direita de quem voa para (vx, vz), olhando de cima com Y para cima
			local ux, uz = -math.sin(bank) * rx, -math.sin(bank) * rz
			t.check(ux * (p.cx - x) + uz * (p.cz - z) > 0, "inclina para o centro da volta")
			local wing, tip = R.GullWing(tt, p)
			t.check(math.abs(wing - p.glide) <= p.flap + 1e-9, "a asa bate até Flap")
			t.check(math.abs(tip - p.tip) <= p.flap / 2 + 1e-9, "a ponta acompanha")
			-- a batida da gaivota de juntas é a mesma, e começa e acaba devagar
			local beats, much = R.GullBeat(tt, p)
			t.check(near(wing, p.glide + p.flap * much * math.sin(2 * math.pi * beats), 1e-6), "a mesma batida")
			t.check(much >= 0 and much <= 1 and near(beats, G.FlapRate * tt, 1e-6), "o quanto ela bate")
			local _, soon = R.GullBeat(tt + 1 / 60, p)
			t.check(math.abs(soon - much) < 0.05, "a asa para de repente")
			if near(wing, p.glide, 1e-9) then
				gliding = true
			else
				flapping = true
			end
		end
		t.check(flapping and gliding, "bate as asas e plana")
	end

	-- máquina de dinheiro (Print = "Nota:1.2", Task 27): a nota sai a cada `every` s; o ciclo conta as notas e a nota vai
	-- de dentro (0) até toda para fora (1) na parte Out do ciclo
	local Pr = W.Print
	t.eq(Pr.Label, "Nota", "a peça que sai")
	t.check(Pr.Every > 0 and Pr.Out > 0 and Pr.Out <= 1 and Pr.Slide > 0, "Config da máquina")
	local label, every = R.LabelValue("Nota:1.2")
	t.eq(label, "Nota", "o rótulo do atributo Print")
	t.check(near(every :: number, 1.2), "a cada 1,2 s")
	local n0, s0 = R.PrintStep(0, 1.2, 0.5)
	t.eq(n0, 0, "primeira nota")
	t.eq(s0, 0, "começa dentro")
	local n1, s1 = R.PrintStep(0.3, 1.2, 0.5)
	t.eq(n1, 0, "a mesma nota")
	t.check(near(s1, 0.5), "metade para fora")
	local n2, s2 = R.PrintStep(1.0, 1.2, 0.5)
	t.check(n2 == 0 and near(s2, 1), "toda para fora até o fim do ciclo")
	local n3, s3 = R.PrintStep(1.25, 1.2, 0.5)
	t.check(n3 == 1 and s3 < 0.1, "a próxima nota")
end
