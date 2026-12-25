--[[
	train_spec: as regras puras do Expresso Cochilo, o trem do Deserto (Shared/TrainRules, Config.Train).
	  - quem atravessou o plano de uma porta, e para que lado;
	  - a perseguição: quantas portadas ela já teve e quando acaba (o tombo do policial apaga o Chased por uns segundos);
	  - a portada: só com a porta descansada, com menos de 2 na perseguição e com alguém vindo atrás; ninguém é esmagado no vão;
	  - quem dá de cara na porta fechada;
	  - o trem que acorda e o descanso dele;
	  - o desenho: a porta que corre, a pálpebra, o balanço, a luz que pisca, o pulo do tatu;
	  - a câmera: que parede some para quem está dentro.
	O frame de uma porta: a origem no meio do vão, -Z = a frente do trem, X = a largura, Y = a altura.
]]
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TrainRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Train
	local S, W = C.Slam, C.Wake

	local function at(x, y, z)
		return { X = x, Y = y, Z = z }
	end

	-- os números do pedido
	t.eq(S.PerChase, 2, "no máximo 2 portadas por perseguição")
	t.eq(S.Rest, 20, "cada porta descansa 20 s")
	t.eq(S.Fall, 2, "o policial perde uns 2 s")
	t.eq(W.Time, 10, "o trem fica acordado uns 10 s")
	t.check(S.Forget > S.Fall + 1, "o tombo do policial apaga o Chased por Fall s: a perseguição tem de durar mais que isso")
	t.check(S.Past > S.Doorway, "a porta só bate com quem passou fora do vão")

	-- atravessou?
	t.eq(R.Crossed(at(0, -1, -1), at(0, -1, 1), S), 1, "da frente para o fim do trem")
	t.eq(R.Crossed(at(0, -1, 1), at(0, -1, -0.5), S), -1, "do fim para a frente")
	t.eq(R.Crossed(at(0, -1, 1), at(0, -1, 2), S), nil, "do mesmo lado")
	t.eq(R.Crossed(at(9, -1, -1), at(9, -1, 1), S), nil, "por fora do trem")
	t.eq(R.Crossed(at(6, -1, -1), at(-2, -1, 1), S), 1, "em diagonal, pelo vão")
	t.eq(R.Crossed(at(0, 14, -1), at(0, 14, 1), S), nil, "por cima do teto")
	t.eq(R.Crossed(at(0, -1, -30), at(0, -1, 30), S), nil, "teleporte não é passar pela porta")
	t.eq(R.Crossed(at(0, -1, 0), at(0, -1, 1), S), nil, "saiu de cima do plano: conta quando chegou nele")
	t.eq(R.Crossed(at(0, -1, -1), at(0, -1, 0), S), 1, "parou em cima do plano: atravessou")

	-- a perseguição
	local run = R.Run()
	t.eq(run.Count, 0, "começa sem portada")
	t.eq(R.Chased(run, false, 100, S), false, "ninguém atrás: não é perseguida")
	t.eq(R.Chased(run, true, 100, S), true, "perseguida")
	run.Count = 1
	t.eq(R.Chased(run, false, 102, S), true, "o policial caiu e o Chased apagou: ainda é a mesma perseguição")
	t.eq(run.Count, 1, "e as portadas dela continuam contadas")
	t.eq(R.Chased(run, true, 100 + S.Forget - 0.1, S), true, "voltou a perseguir a tempo")
	t.eq(run.Count, 1, "mesma perseguição")
	t.eq(R.Chased(run, false, 100 + 2 * S.Forget, S), false, "passou o prazo: acabou")
	t.eq(run.Count, 0, "a próxima começa do zero")

	-- pode bater?
	local door = R.Door()
	t.eq(R.CanSlam(door, { Count = 0 }, 50, S), true, "porta descansada")
	t.eq(R.CanSlam(door, { Count = 1 }, 50, S), true, "a segunda da perseguição")
	t.eq(R.CanSlam(door, { Count = 2 }, 50, S), false, "a terceira não")
	R.Slam(door, { Count = 0 }, 50, S)
	t.eq(R.CanSlam(door, { Count = 0 }, 69.9, S), false, "descansando")
	t.eq(R.CanSlam(door, { Count = 0 }, 70, S), true, "descansou 20 s")
	t.eq(R.Shut(door, 50), true, "fechada"); t.eq(R.Shut(door, 50 + S.Hold - 0.01), true, "ainda fechada"); t.eq(R.Shut(door, 50 + S.Hold), false, "abriu sozinha")
	t.check(S.Hold >= S.Fall and S.Hold < 4, "fica fechada o tempo do tombo, e logo abre: ninguém fica preso")
	local counted = { Count = 1 }
	R.Slam(R.Door(), counted, 10, S)
	t.eq(counted.Count, 2, "conta na perseguição")

	-- tem alguém vindo atrás? side = o lado para onde a pessoa passou
	t.eq(R.Chaser(1, { at(0, -1, -8) }, S), 1, "atrás dela, do outro lado")
	t.eq(R.Chaser(1, { at(0, -1, 6) }, S), nil, "do mesmo lado que ela: a porta não serve para nada")
	t.eq(R.Chaser(-1, { at(0, -1, -8), at(1, -1, 12) }, S), 2, "o que está do outro lado")
	t.eq(R.Chaser(1, { at(0, -1, -(S.Reach + 1)) }, S), nil, "longe demais")
	t.eq(R.Chaser(1, {}, S), nil, "ninguém")

	-- o vão livre: a porta não fecha em cima de ninguém
	t.eq(R.Free({ at(0, -1, 5) }, S), true, "longe do vão")
	t.eq(R.Free({ at(0, -1, 0.5) }, S), false, "alguém no vão")
	t.eq(R.Free({ at(8, -1, 0.5) }, S), true, "do lado de fora da parede")
	t.eq(R.Free({ at(0, 13, 0.5) }, S), true, "em cima do teto")
	t.eq(R.Through(1, at(0, -1, S.Past), S), true, "passou"); t.eq(R.Through(1, at(0, -1, S.Past - 0.1), S), false, "ainda na porta")
	t.eq(R.Through(-1, at(0, -1, -3), S), true, "passou para a frente")

	-- quem dá de cara nela
	t.eq(R.Bumps(1, at(0, -1, -2), S), true, "chegou nela")
	t.eq(R.Bumps(1, at(0, -1, -(S.Bump + 0.1)), S), false, "ainda não chegou")
	t.eq(R.Bumps(1, at(0, -1, 2), S), false, "do lado de quem fugiu")
	t.eq(R.Bumps(1, at(7, -1, -2), S), false, "do lado de fora do trem")
	t.check(S.Bump > S.Doorway, "quem está colado no vão já leva a porta na cara, em vez de ser empurrado por ela")

	-- o baque joga quem bateu um pouco para trás, no meio do corredor: no tombo o pé vai 2,73 studs à frente da raiz, e não pode atravessar a porta
	local back = R.Recoil(1, at(0.4, -1, -1.2), S)
	t.eq(back.Z, -S.Back, "colado na porta: vai para trás"); t.eq(back.X, 0.4, "sem sair do lugar para os lados"); t.eq(back.Y, -1, "no mesmo piso")
	t.eq(R.Recoil(1, at(0, -1, -(S.Back + 0.2)), S).Z, -(S.Back + 0.2), "já estava longe o bastante: cai onde está")
	t.eq(R.Recoil(-1, at(0, -1, 1), S).Z, S.Back, "quem vem do outro lado vai para o lado dele")
	t.eq(R.Recoil(1, at(-3, -1, -1), S).X, -S.Lane, "nunca para cima de um móvel")
	t.check(S.Back >= 2.73 + 0.3 and S.Back <= S.Bump, "o pé não passa da folha da porta, e ninguém é puxado para mais longe do que a batida alcança")
	t.check(S.Shove < 0.42, "o empurrão acaba antes de ele chegar ao chão (BodyClips.Slip)")

	-- o trem que acorda
	t.eq(R.Wakes(nil, 100, W), true, "a primeira vez")
	t.eq(R.Wakes(100, 100 + W.Time, W), false, "ainda caindo no sono")
	t.eq(R.Wakes(100, 100 + W.Time + W.Rest, W), true, "dormiu: pode acordar de novo")

	-- a porta que corre: 0 = aberta, 1 = fechada
	t.eq(R.Leaf(-1, S), 0, "antes: aberta"); t.eq(R.Leaf(0, S), 0, "começa aberta")
	t.eq(R.Leaf(S.Close, S), 1, "bateu"); t.eq(R.Leaf(S.Hold, S), 1, "fechada até o fim")
	t.eq(R.Leaf(S.Hold + S.Open, S), 0, "abriu de novo"); t.eq(R.Leaf(nil, S), 0, "nunca bateu")
	local last = 0
	for k = 0, 20 do
		local v = R.Leaf(S.Close * k / 20, S)
		t.check(v >= last and v <= 1, "fecha sem voltar"); last = v
	end
	t.check(S.Close <= 0.2, "bate depressa")

	-- a pálpebra: 0 = dormindo (meio fechada), 1 = arregalada
	t.eq(R.Eye(nil, W), 0, "dormindo"); t.eq(R.Eye(-1, W), 0); t.eq(R.Eye(W.Time, W), 0, "dormiu de novo")
	t.check(R.Eye(1.2, W) > 0.95, "abriu"); t.check(R.Eye(W.Time - 0.3, W) < 0.3, "quase dormindo")
	for k = 0, 100 do
		local v = R.Eye(W.Time * k / 100, W)
		t.check(v >= 0 and v <= 1, "a pálpebra fica entre 0 e 1")
	end

	-- o balanço: nada nas pontas, pouco no meio, nunca mais que Rock graus
	t.eq(R.Rock(nil, 1, W), 0); t.eq(R.Rock(0, 1, W), 0, "começa parado"); t.eq(R.Rock(W.Time, 1, W), 0, "acaba parado")
	local most = 0
	for k = 0, 200 do
		most = math.max(most, math.abs(R.Rock(W.Time * k / 200, 2, W)))
	end
	t.check(most > 0.3 * W.Rock and most <= W.Rock, "balança até Rock graus (" .. most .. ")")

	-- as luzes piscam (sem estroboscópio: no máximo 3 por segundo) e ficam acesas dormindo
	t.eq(R.Lamp(nil, 1, W), 1, "dormindo: acesa"); t.eq(R.Lamp(W.Time, 1, W), 1, "voltou ao normal")
	local flips, before = 0, 1
	for k = 1, 1000 do
		local v = R.Lamp(W.Time * k / 1000, 1, W)
		t.check(v >= 0 and v <= 1, "brilho entre 0 e 1")
		if (v < 0.5) ~= (before < 0.5) then
			flips += 1
		end
		before = v
	end
	t.check(flips >= 4 and flips <= 2 * 3 * W.Time, "pisca, mas não é estroboscópio (" .. flips .. ")")

	-- o tatu: pula e volta para o degrau
	t.eq(R.Hop(nil, W), 0); t.eq(R.Hop(0, W), 0, "sentado"); t.eq(R.Hop(W.Time, W), 0, "sentado de novo")
	local high = 0
	for k = 0, 400 do
		local h = R.Hop(W.Time * k / 400, W)
		t.check(h >= 0, "não afunda no degrau"); high = math.max(high, h)
	end
	t.check(high > 1 and high <= W.Hop + 1e-6, "o susto (" .. high .. ")")

	-- a câmera: o carro tem o meio em 0, meia largura 5, meio comprimento 14.75 e altura de -2 a 11 (no frame do carro)
	local box = { X = 5, Y0 = -2, Y1 = 11, Z = 14.75 }
	t.eq(R.Inside(at(0, 3, 0), box), true); t.eq(R.Inside(at(0, 3, 15), box), false); t.eq(R.Inside(at(6, 3, 0), box), false)
	t.eq(R.Blocks(at(-14, 9, 0), at(0, 5, 0), box), true, "a câmera de fora, na rua")
	t.eq(R.Blocks(at(0, 16, 9), at(0, 5, 0), box), true, "a câmera por cima do teto")
	t.eq(R.Blocks(at(0, 8, 10), at(0, 5, 0), box), false, "a câmera dentro do mesmo carro")
	t.eq(R.Blocks(at(-20, 9, 40), at(-20, 5, 20), box), false, "nem passa por ele")
	t.eq(R.Blocks(at(0, 8, 26), at(0, 5, 14), box), true, "a câmera no carro de trás: a parede da ponta deste some")
	-- a parede da ponta de dentro: some quando a linha da câmera não passa pelo vão da porta (5 x 8, do piso para cima)
	local hole = { X = 2.5, Y0 = 0, Y1 = 8 }
	t.eq(R.EndHides(at(0, 6, -4), at(0, 5, 4), 0, hole), false, "a linha passa pela porta")
	t.eq(R.EndHides(at(0, 14, -4), at(0, 5, 4), 0, hole), true, "a linha passa por cima da porta")
	t.eq(R.EndHides(at(4, 6, -4), at(3, 5, 4), 0, hole), true, "a linha passa ao lado da porta")
	t.eq(R.EndHides(at(0, 14, 9), at(0, 5, 4), 0, hole), false, "os dois do mesmo lado")
end
