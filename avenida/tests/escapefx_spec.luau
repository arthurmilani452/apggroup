-- As contas dos efeitos da fuga (Shared/EscapeFxRules): a nuvem, o pulo e a inclinação do skate
return function(t)
	local E = t.require("ReplicatedStorage/Shared/EscapeFxRules")
	local F = t.require("ReplicatedStorage/Shared/Config").FX.Escape

	-- a nuvem: a quantidade pedida, dentro do raio, apoiada no chão e sem buraco no meio
	for _, n in { F.Smoke.Balls, F.Smoke.LowBalls, 4 } do
		local balls = E.Cloud(n)
		t.eq(#balls, n)
		local top = 0
		for _, b in balls do
			local far = math.sqrt(b.X * b.X + b.Z * b.Z) + b.R
			t.check(far <= 1.15, "bola fora da nuvem: " .. far)
			t.check(b.Y - b.R <= 0.6, "bola voando longe do resto")
			t.check(b.Layer >= 1 and b.Layer <= #F.Smoke.Colors, "cor da camada")
			top = math.max(top, b.Y + b.R)
		end
		t.check(top >= 0.9 and top <= 1.3, "a nuvem é redonda: altura " .. top)
	end
	-- vizinhas da roda de baixo se encostam (é nuvem, não colar de contas)
	local ring = {}
	for _, b in E.Cloud(F.Smoke.Balls) do
		if b.Layer == 1 then
			table.insert(ring, b)
		end
	end
	for i, a in ring do
		local b = ring[i % #ring + 1]
		t.check(math.sqrt((a.X - b.X) ^ 2 + (a.Z - b.Z) ^ 2) < (a.R + b.R) * 0.95, "vão entre as bolas de baixo")
	end

	-- nasce com um pulinho, fica e some
	t.eq((E.Puff(0, 6, 0, F.Smoke, false)), 0)
	local size, gone = E.Puff(3, 6, 0, F.Smoke, false)
	t.eq(size, 1)
	t.eq(gone, 0)
	local top = 0
	for i = 0, 100 do
		top = math.max(top, (E.Puff(F.Smoke.Pop * i / 100, 6, 0, F.Smoke, false)))
	end
	t.check(top > 1.05 and top < 1.2, "o pulinho: " .. top)
	t.eq(select(2, E.Puff(6, 6, 0, F.Smoke, false)), 1, "no fim não sobra nada")
	t.eq((E.Puff(0.05, 6, 0.1, F.Smoke, false)), 0, "a bola espera a vez dela")
	-- menos movimento: sem pulo, só aparece e some
	for i = 1, 60 do
		local s = E.Puff(6 * i / 60, 6, 0, F.Smoke, true)
		t.eq(s, 1)
	end
	-- nuvem curtinha não quebra
	t.eq(select(2, E.Puff(0.5, 0.5, 0, F.Smoke, false)), 1)

	t.eq(E.Arc(0), 0)
	t.eq(E.Arc(1), 0)
	t.eq(E.Arc(0.5), 1)
	t.eq(E.Arc(7), 0)

	-- o pulo no esconderijo: no arbusto, sai do chão e volta a ele; na lixeira, passa por cima da borda (1,12 do modelo na escala 2,2:
	-- 2,46 studs) e acaba lá dentro, com a cabeça (que fica a 4,43 da sola quando ele se encolhe) abaixo dela
	local bush, bin = F.Hide, F.Hide.Lixeira
	t.eq(E.Hop(0, bush), 0)
	t.eq(E.Hop(1, bush), 0)
	t.eq(E.Hop(0.5, bush), bush.Arc)
	local rim = 1.12 * 2.2
	t.eq(E.Hop(0, bin), 0)
	t.check(E.Hop(1, bin) + 4.43 < rim, "a cabeça fica para dentro")
	for i = 0, 20 do
		local u = i / 20
		local far = bin.From * (1 - u) -- do meio do corpo ao meio da lixeira
		if far >= 1.2 and far <= 2.4 then -- os pés (encolhidos, 0,9 acima da sola parada) por cima da borda
			t.check(E.Hop(u, bin) + 0.9 > rim, "bate o pé na borda: " .. u)
		end
	end

	-- a tampa: abre depressa, espera a pessoa cair lá dentro, bate e dá um pulinho pequeno; nunca entra na lixeira
	local lid = F.HideShake.Lid
	t.eq(E.Lid(0, 0.55, lid), 0)
	t.eq(E.Lid(lid.Up, 0.55, lid), lid.Open)
	t.eq(E.Lid(0.54, 0.55, lid), lid.Open)
	t.check(math.abs(E.Lid(0.55 + lid.Down, 0.55, lid)) < 1e-6, "fechou")
	t.check(math.abs(E.Lid(0.55 + 2 * lid.Down, 0.55, lid)) < 1e-6, "e parou no lugar")
	for i = 0, 100 do
		local a = E.Lid(i / 100, 0.55, lid)
		t.check(a >= -1e-9 and a <= lid.Open + 1e-9, "tampa em " .. a)
		if i / 100 > 0.55 + lid.Down then
			t.check(a <= lid.Open * 0.15, "só um pulinho")
		end
	end
	t.check(lid.Pop > lid.Up and lid.Open + 15 <= 90, "abre inteira antes de bater e não passa de deitada para trás")

	-- o skate tomba para dentro da curva, com limite
	t.check(E.Lean(1, F.Skate) > 0 and E.Lean(-1, F.Skate) < 0)
	t.eq(E.Lean(100, F.Skate), F.Skate.Lean)
	t.eq(E.Lean(0 / 0, F.Skate), 0)
	t.check(math.abs(E.YawTurn(3.1, -3.1) - (2 * math.pi - 6.2)) < 1e-9, "pelo lado mais curto")
	t.check(E.Ease(0, 1, 7, 0.1) > 0 and E.Ease(0, 1, 7, 100) <= 1)

	-- os tremores: efeito da fuga longe do jogador não sacode, e nenhum passa do impacto de um taco
	local Shake = t.require("ReplicatedStorage/Shared/Config").FX.Shake
	for _, name in { "Smoke", "Slip", "HideShake", "SewerBurst", "SkateTrail" } do
		t.check(type(Shake[name]) == "number" and Shake[name] <= 0.25, "Shake." .. name)
	end
end
