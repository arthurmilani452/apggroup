-- O povo reagindo ao alarme (Shared/CrowdRules): onde o atendente aparece, os engradados e o pulo do cachorro.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/CrowdRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local W = Config.Crowd
	local C = W.Clerk

	-- o balcão da loja grande (28 x 6,2 x 6), o caixa no meio (8 de largura), a porta para o lado -Z
	local big = R.Spots({ 28, 6.22, 6 }, { 0, 0, 8, 5 }, { 0, 27 }, -3.11, C)
	t.check(#big >= 4, "loja grande: poucos lugares")
	for i, s in big do
		t.check(s.z > 3 + 0.9, "atendente dentro do balcão")
		t.check(math.abs(s.x) - 1.1 > 4 and math.abs(s.x) < 14, "atendente atrás do caixa, ou fora do balcão")
		t.check(math.abs(s.lift - (6.22 - C.Show)) < 1e-6, "a subida não é a do balcão")
		t.check(math.abs(-math.sin(s.yaw)) < 1e-6 and -math.cos(s.yaw) < -0.99, "não olha para a porta") -- olha para -Z
		t.check(i == 1 or math.abs(big[i].x) >= math.abs(big[1].x) - 1e-6, "o primeiro não é o mais perto do caixa")
	end
	-- a porta do outro lado: tudo espelha
	local back = R.Spots({ 28, 6.22, 6 }, { 0, 0, 8, 5 }, { 0, -27 }, -3.11, C)
	t.check(back[1].z < -3.9 and -math.cos(back[1].yaw) > 0.99, "a porta do outro lado não vira o atendente")
	-- o balcão de lado (a porta no X)
	local side = R.Spots({ 6, 6.22, 28 }, { 0, 0, 5, 8 }, { 20, 0 }, -3.11, C)
	t.check(side[1].x > 3.9 and math.abs(side[1].z) > 4 and -math.sin(side[1].yaw) < -0.99, "balcão de lado")
	-- a lojinha: o balcão baixo não pede engradado
	local small = R.Spots({ 8, 2.9, 3 }, { 0, 0, 2.8, 2 }, { 0, -14 }, -1.45, C)
	t.check(#small >= 1, "lojinha sem lugar")
	t.eq(small[1].lift, 0, "lojinha com engradado")
	t.eq(R.Crates(small[1].lift, W.Crate.H), 0, "engradado à toa")
	local n, h = R.Crates(6.22 - C.Show, W.Crate.H)
	t.check(n == 2 and math.abs(n * h - (6.22 - C.Show)) < 1e-6 and h > 1.2 and h < 2.2, "os engradados não somam a subida")

	-- sobe com um passinho a mais, fica e se abaixa, sem pulo no meio
	t.check(R.Up(0, C) == 0 and R.Up(C.Time, C) == 0, "não começa nem acaba abaixado")
	local last, most = 0, 0
	for i = 0, 600 do
		local up = R.Up(C.Time * i / 600, C)
		most = math.max(most, up)
		t.check(math.abs(up - last) < 0.12, "salto no meio da subida")
		last = up
	end
	t.check(most > 1.02 and most < 1.25 and R.Up(2, C) == 1, "a subida não passa um pouco do lugar")

	-- o cachorro pula, sem sair do chão no começo nem no fim
	local high = 0
	for i = 0, 300 do
		local j = R.Jump(W.Dog.Time * i / 300, W.Dog)
		t.check(j >= 0, "cachorro embaixo do chão")
		high = math.max(high, j)
	end
	t.check(high > 0.8 and high < 1.5 and R.Jump(0, W.Dog) == 0 and R.Jump(W.Dog.Time, W.Dog) == 0, "pulo do cachorro")
end
