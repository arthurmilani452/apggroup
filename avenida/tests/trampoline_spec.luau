-- Trampolins (Task 14): a velocidade do pulo, a altura com e sem malote e a curva em que a lona afunda e volta com mola.
return function(t)
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local T = Config.Trampoline
	local near = function(a, b, e) return math.abs(a - b) <= (e or 1e-6) end

	t.eq(T.Height, 30, "altura do trampolim")
	t.eq(T.CarryHeight, 8, "altura com malote")
	t.eq(T.Cooldown, 0.5, "intervalo")
	t.check(T.CarryHeight < T.Height, "com malote pula menos (não dá para fugir por cima do muro)")

	-- v = raiz(2 g h): sobe exatamente a altura pedida
	local g = 196.2
	t.check(near(F.BounceSpeed(30, g), math.sqrt(2 * g * 30)), "velocidade com a altura de 30")
	t.check(near(F.BounceSpeed(30, g), 108.5, 0.1), "o número: 108,5 studs/s")
	t.check(near(F.BounceSpeed(8, g), math.sqrt(2 * g * 8)) and near(F.BounceSpeed(8, g), 56.03, 0.01), "velocidade com malote")
	t.check(near(F.BounceSpeed(30, g) ^ 2 / (2 * g), 30), "a altura volta da velocidade")
	t.eq(F.BounceSpeed(0, g), 0, "altura zero")
	t.eq(F.BounceSpeed(-5, g), 0, "altura negativa não vira número imaginário")
	t.eq(F.BounceSpeed(30, 0), 0, "sem gravidade não calcula")

	-- a altura: sem malote Height, com malote CarryHeight
	t.eq(F.BounceHeight(false), 30, "sem malote")
	t.eq(F.BounceHeight(true), 8, "com malote")

	-- a lona afunda e volta em DipTime com mola
	t.eq(F.PadDip(0), 0, "começa parada")
	t.eq(F.PadDip(-1), 0, "antes do pulo")
	t.eq(F.PadDip(T.DipTime), 0, "volta ao lugar")
	t.eq(F.PadDip(T.DipTime + 1), 0, "depois de acabar")
	t.check(near(F.PadDip(T.DownTime), T.Dip, 1e-9), "no fundo: 0,6")
	local deepest, highest = 0, 0
	local steps = 700
	for i = 0, steps do
		local d = F.PadDip(T.DipTime * i / steps)
		deepest = math.max(deepest, d)
		highest = math.min(highest, d)
	end
	t.check(near(deepest, T.Dip, 1e-3), "nunca afunda mais que Dip")
	t.check(highest < -0.02 and highest > -0.5 * T.Dip, "a mola passa do ponto e sobe um pouco acima da lona parada")
	local prev = 0
	for i = 1, 20 do
		local d = F.PadDip(T.DownTime * i / 20)
		t.check(d >= prev - 1e-9, "desce sem voltar")
		prev = d
	end
	t.check(T.DownTime > 0 and T.DownTime < T.DipTime / 2, "a descida é a parte curta")
end
