-- Mar mais vivo (fase 3, Task 31; spec A.9 item 7): as contas puras do WorldLife (StarterPlayerScripts) no
-- Shared/WorldLifeRules para o mar da Praia: o arco do salto dos peixes e do golfinho (onde está, a altura, o nariz seguindo
-- o arco, onde fura a água), o tempo até o próximo salto, o rumo, o cardume e a espuma que vai e volta; e os números do
-- Config.WorldLife.Fish, .Dolphin e .Foam.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WorldLifeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local W = Config.WorldLife
	local near = function(a, b, e)
		return math.abs(a - b) <= (e or 1e-6)
	end
	local F, D, Fo = W.Fish, W.Dolphin, W.Foam

	-- o Config: peixes a cada 5 a 10 s, golfinho a cada 30 a 60 s (o brief), e o golfinho maior que o peixe
	t.check(F ~= nil and D ~= nil and Fo ~= nil, "Config.WorldLife.Fish, .Dolphin e .Foam")
	t.eq(F.Every[1], 5, "peixes: no mínimo 5 s entre os saltos")
	t.eq(F.Every[2], 10, "peixes: no máximo 10 s")
	t.eq(D.Every[1], 30, "golfinho: no mínimo 30 s")
	t.eq(D.Every[2], 60, "golfinho: no máximo 60 s")
	t.check(F.School >= 1 and F.School == math.floor(F.School), "até School peixes juntos")
	t.check(D.Length > F.Length and D.Height > F.Height and D.Depth >= F.Depth, "o golfinho salta mais longe e mais alto")
	-- o salto (o cardume inteiro) acaba antes do próximo: as mesmas peças (os clones) servem de novo
	t.check(F.Every[1] >= F.Time + F.Stagger * (F.School - 1) + 0.5, "o cardume volta para a água antes do próximo salto")
	t.check(D.Every[1] >= D.Time + 0.5, "o golfinho volta para a água antes do próximo salto")
	for _, L in { F, D } do
		t.check(L.Time > 0 and L.Length > 0 and L.Height > 0 and L.Depth > 0, "salto com tempo, alcance, altura e fundura")
		-- a gravidade que o arco tem (8 (Height + Depth) / Time²): pula como coisa de verdade, nem pena nem pedra
		local g = 8 * (L.Height + L.Depth) / (L.Time * L.Time)
		t.check(g >= 15 and g <= 60, "gravidade do arco entre 15 e 60 studs/s²")
		t.check(L.Turn >= 0 and L.Turn <= 60, "o rumo perto do comprido da praia")
		t.check(L.Splash >= 1, "espirra água ao sair e ao entrar")
	end
	t.check(#F.Colors >= 3, "peixes de várias cores")
	for _, c in F.Colors do
		t.check(#c == 3 and math.max(c[1], c[2], c[3]) >= 200, "cor forte")
	end
	t.check(Fo.Period >= 3 and Fo.Period <= 10, "a espuma vai e volta devagar")
	t.check(Fo.Alpha[1] >= 0 and Fo.Alpha[1] < Fo.Alpha[2] and Fo.Alpha[2] < 1, "mais branca lá na areia, nunca some")
	t.check(Fo.Drift >= 0, "os desenhos correm devagar ao longo da praia")
	-- a peça é a faixa de espuma (a renda da Texture pode ou não apagar junto com ela): branca e meio transparente, mais
	-- branca lá na areia, nunca some nem fica sólida
	t.check(Fo.Part ~= nil and 0.5 <= Fo.Part[1] and Fo.Part[1] < Fo.Part[2] and Fo.Part[2] <= 0.7, "a faixa de 0,5 a 0,7")

	-- o arco do salto: sai de Depth abaixo da água, anda Length, sobe até Height no meio e volta a Depth abaixo
	for _, L in { F, D } do
		local a0, y0, p0 = R.Leap(0, L)
		t.check(near(a0, 0) and near(y0, -L.Depth), "começa embaixo d'água, no começo")
		t.check(p0 > math.rad(30), "sai de nariz para cima")
		local am, ym, pm = R.Leap(0.5, L)
		t.check(near(am, L.Length / 2) and near(ym, L.Height) and near(pm, 0), "no meio, em cima, deitado")
		local a1, y1, p1 = R.Leap(1, L)
		t.check(near(a1, L.Length) and near(y1, -L.Depth) and near(p1, -p0), "volta embaixo d'água, de nariz para baixo")
		local ax, ay = R.Leap(-0.5, L)
		local bx, by = R.Leap(1.5, L)
		t.check(near(ax, 0) and near(ay, -L.Depth) and near(bx, L.Length) and near(by, -L.Depth), "fora de 0 a 1, para na ponta")
		local last = -math.huge
		for i = 0, 200 do
			local u = i / 200
			local a, y, p = R.Leap(u, L)
			t.check(y <= L.Height + 1e-9 and y >= -L.Depth - 1e-9, "entre o fundo e o alto")
			t.check(a >= last, "sempre para a frente")
			last = a
			local _, y2, p2 = R.Leap(1 - u, L)
			t.check(near(y, y2) and near(p, -p2), "o arco é simétrico")
			t.check((u < 0.5 and p > 0) or (u > 0.5 and p < 0) or near(u, 0.5), "sobe na primeira metade, desce na segunda")
			-- o nariz segue o arco: a inclinação é a da curva naquele ponto
			local e = 1e-5
			local aa, ya = R.Leap(math.max(u - e, 0), L)
			local ab, yb = R.Leap(math.min(u + e, 1), L)
			t.check(near(p, math.atan2(yb - ya, ab - aa), 1e-4), "o nariz na direção do arco")
		end
	end

	-- onde fura a água: a altura é 0 na saída e na volta, simétricas
	for _, L in { F, D } do
		local uo, ui = R.LeapSurface(L)
		t.check(uo > 0 and uo < 0.5 and ui > 0.5 and ui < 1, "sai depois de começar e volta antes de acabar")
		t.check(near(uo + ui, 1), "simétricas")
		local _, yo = R.Leap(uo, L)
		local _, yi = R.Leap(ui, L)
		t.check(near(yo, 0, 1e-9) and near(yi, 0, 1e-9), "na linha da água")
		local _, below = R.Leap(uo * 0.5, L)
		local _, above = R.Leap((uo + ui) / 2, L)
		t.check(below < 0 and above > 0, "antes embaixo, no meio em cima")
	end
	local so, si = R.LeapSurface({ Length = 5, Height = 2, Depth = 0 })
	t.check(near(so, 0) and near(si, 1), "sem fundura: sai no começo e volta no fim")

	-- o tempo até o próximo salto: sorteado entre Every[1] e Every[2]
	t.eq(R.LeapGap(0, F.Every), 5, "o mais curto")
	t.check(near(R.LeapGap(1, F.Every), 10), "o mais longo")
	t.check(near(R.LeapGap(0.5, D.Every), 45), "o golfinho no meio")
	t.eq(R.LeapGap(-1, F.Every), 5, "sorteio fora de 0 a 1 fica no intervalo")
	t.eq(R.LeapGap(2, D.Every), 60, "sorteio fora de 0 a 1 fica no intervalo")
	for i = 0, 99 do
		local g = R.LeapGap(i / 100, F.Every)
		t.check(g >= 5 and g <= 10, "entre 5 e 10 s")
	end

	-- o rumo: ao longo da praia (para +X ou -X), girado até Turn graus; os dois sentidos aparecem
	local plus, minus = false, false
	for i = 0, 40 do
		for j = 0, 10 do
			local dx, dz = R.LeapDir(i / 40, j / 10, F.Turn)
			t.check(near(dx * dx + dz * dz, 1, 1e-9), "rumo de tamanho 1")
			t.check(math.abs(dx) >= math.cos(math.rad(F.Turn)) - 1e-9, "até Turn graus do comprido da praia")
			if dx > 0 then
				plus = true
			else
				minus = true
			end
		end
	end
	t.check(plus and minus, "para os dois lados")
	local dx0, dz0 = R.LeapDir(0.2, 0.5, 30)
	t.check(near(dx0, 1) and near(dz0, 0), "sem giro, reto para +X")

	-- o cardume: n peixes lado a lado (Spread entre vizinhos), um atrás do outro (Stagger s)
	local side, delay = R.School(1, 1, 2, 0.2)
	t.check(near(side, 0) and near(delay, 0), "um peixe só: no ponto, na hora")
	local sum = 0
	for k = 1, 3 do
		local s, d = R.School(k, 3, 2.2, 0.2)
		sum += s
		t.check(math.abs(s) <= 2.2 * (3 - 1) / 2 + 1e-9, "até Spread * (n - 1) / 2 do ponto")
		t.check(near(d, (k - 1) * 0.2), "um atrás do outro")
	end
	t.check(near(sum, 0), "o cardume em volta do ponto")
	local s1 = R.School(1, 2, 2, 0)
	local s2 = R.School(2, 2, 2, 0)
	t.check(near(s2 - s1, 2), "vizinhos a Spread um do outro")

	-- a espuma vai para a areia e volta (o quanto, de -amp a amp) e fica mais branca lá na areia
	local lo, hi = math.huge, -math.huge
	for i = 0, 400 do
		local tt = i * Fo.Period / 200
		local off, alpha = R.Foam(tt, 1.2, Fo.Period, 0.7, Fo.Alpha)
		t.check(math.abs(off) <= 1.2 + 1e-9, "até amp de cada lado")
		t.check(alpha >= Fo.Alpha[1] - 1e-9 and alpha <= Fo.Alpha[2] + 1e-9, "a transparência no intervalo")
		local off2, alpha2 = R.Foam(tt + Fo.Period, 1.2, Fo.Period, 0.7, Fo.Alpha)
		t.check(near(off, off2, 1e-9) and near(alpha, alpha2, 1e-9), "repete a cada Period s")
		lo, hi = math.min(lo, off), math.max(hi, off)
	end
	t.check(near(lo, -1.2, 1e-3) and near(hi, 1.2, 1e-3), "vai e volta inteiro")
	local up, upAlpha = R.Foam(Fo.Period / 4, 1.0, Fo.Period, 0, Fo.Alpha)
	local back, backAlpha = R.Foam(3 * Fo.Period / 4, 1.0, Fo.Period, 0, Fo.Alpha)
	t.check(near(up, 1) and near(upAlpha, Fo.Alpha[1]), "lá na areia: mais branca")
	t.check(near(back, -1) and near(backAlpha, Fo.Alpha[2]), "de volta no mar: mais clara")
	local _, partUp = R.Foam(Fo.Period / 4, 1.0, Fo.Period, 0, Fo.Part)
	local _, partBack = R.Foam(3 * Fo.Period / 4, 1.0, Fo.Period, 0, Fo.Part)
	t.check(near(partUp, Fo.Part[1]) and near(partBack, Fo.Part[2]), "a faixa também fica mais branca lá na areia")
	local a1 = R.Foam(1, 1, Fo.Period, 0, Fo.Alpha)
	local a2 = R.Foam(1, 1, Fo.Period, 2, Fo.Alpha)
	t.check(not near(a1, a2, 1e-3), "cada faixa na sua fase")
end
