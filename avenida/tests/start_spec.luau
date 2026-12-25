-- O começo de quem é novo (StartRules, Config.Start): corre mais só até a primeira entrega, e as notas marcam o caminho até a loja do tutorial
return function(t)
	local S = t.require("ReplicatedStorage/Shared/StartRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local HB = t.require("ReplicatedStorage/Shared/HeistBook")
	local R = t.require("ReplicatedStorage/Shared/RouteRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C, T = Config.Start, Config.Tutorial
	local function save(step, delivered, trail)
		return { Tutorial = step, Stats = { Delivered = delivered or 0 }, Trail = trail }
	end

	-- até a primeira entrega, e nunca depois (nem com o save estranho)
	for step = 0, 3 do
		t.check(S.Fresh(save(step)), "passo " .. step .. ": ainda é o começo")
	end
	for step = 4, T.Steps + 1 do
		t.check(not S.Fresh(save(step)), "passo " .. step .. ": acabou")
	end
	t.check(not S.Fresh(save(2, 1)), "quem já entregou um malote não é mais novo")
	for _, odd in { false, 7, "x" } do
		t.check(not S.Fresh(odd), "sem save, a velocidade de sempre")
	end
	t.check(not S.Fresh(nil), "sem save, a velocidade de sempre")
	t.check(S.Fresh({}), "save sem os campos = jogador novo")

	-- o último passo: qualquer arma serve, e depois de algumas entregas ele acaba sozinho (senão a polícia nunca viria atrás de quem pula o Chinelo)
	local function armed(weapons, delivered)
		return S.Armed({ Tutorial = 5, Weapons = weapons, Stats = { Delivered = delivered or 1 } })
	end
	t.check(not armed({ Soco = 1 }), "só o soco: ainda falta comprar")
	t.check(armed({ Soco = 1, Chinelo = 1 }) and armed({ Soco = 1, TacoMadeira = 1 }), "o Chinelo ou qualquer outra")
	t.check(not armed({ Soco = 1, Inventada = 1 }), "arma que não existe não conta")
	t.check(not armed({ Soco = 1 }, T.Enough - 1) and armed({ Soco = 1 }, T.Enough), "na entrega Enough o passo acaba")
	t.check(not S.Armed(nil) and not S.Armed({}) and not S.Armed(7), "save estranho não termina nada")

	-- a velocidade: sobe até a do começo, nunca diminui a de ninguém, e volta a ser a da esteira
	t.eq(S.Speed(F.WalkSpeed(0), save(0)), C.Speed)
	t.eq(S.Speed(F.WalkSpeed(80), save(0)), 72, "quem já corre mais continua correndo mais")
	t.eq(S.Speed(F.WalkSpeed(0), save(4, 1)), 24, "depois da entrega, a de sempre")
	t.eq(S.Speed(F.WalkSpeed(0), nil), 24)
	t.check(C.Speed > F.WalkSpeed(30) and C.Speed < F.WalkSpeed(Config.Treadmill.MaxLevel), "um gosto da esteira boa, sem passar da melhor")
	t.check(C.Speed > 36 and C.Speed > 1.5 * F.WalkSpeed(0), "e corre mais que na versão de 24/12 (36), bem acima de quem ainda não treinou: a queda se sente")

	-- as notas: só nos passos 1 e 2 e enquanto sobra alguma
	t.check(S.Notes(save(0)) and S.Notes(save(1)) and S.Notes(save(2, 0, 5)), "aparecem até o caixa")
	t.check(not S.Notes(save(3)), "com o malote na mão ele volta para casa: sem notas")
	t.check(not S.Notes(save(1, 1)) and not S.Notes(nil), "nem para quem não é novo")
	t.check(not S.Notes(save(1, 0, S.Full())), "pegou todas")
	t.check(S.Street(save(0)) and S.Street(save(2, 0, S.Full())), "nasce virado para a rua até roubar o caixa, com ou sem notas")
	t.check(not S.Street(save(3)) and not S.Street(save(1, 1)) and not S.Street(nil), "depois, para a casa")
	t.eq(S.Left(0), C.Notes)
	t.eq(S.Left(S.Full()), 0)
	t.eq(S.Left(nil), C.Notes, "save antigo, sem o campo")
	t.eq(S.Left(-3), C.Notes, "save estranho não quebra")
	local mask = 0
	for i = 1, C.Notes do
		t.check(not S.Has(mask, i), "ainda não pegou a " .. i)
		mask = S.Add(mask, i)
		t.check(S.Has(mask, i), "pegou a " .. i)
		t.eq(S.Left(mask), C.Notes - i)
		t.eq(S.Add(mask, i), mask, "de novo não conta")
	end
	t.eq(mask, S.Full())
	t.eq(S.Add(5, C.Notes + 1), 5, "nota que não existe")

	-- o dinheiro: um agrado, menos que o primeiro roubo, e o total é sempre o mesmo
	local first = Config.Shops[T.TargetShop].Money
	t.check(C.Notes * C.Value >= first / 2 and C.Notes * C.Value < first, "menos que o caixa da Pastelaria")
	t.check(C.Notes <= 30, "cabe num número do save")

	-- o caminho das 7 bases: as notas em fila, no mesmo passo, da frente dele até perto do caixa
	local goal = HB.Find(T.TargetShop).At
	local doors = R.AllDoors()
	local slowest, quickest = 0, math.huge
	for n, angle in Config.Map.PlotAngles do
		local a, r = math.rad(angle), Config.Map.PlotRadius - 24 -- onde ele nasce, na frente da casa
		local from = { X = r * math.cos(a), Z = r * math.sin(a) }
		local trail = S.Trail(from, goal)
		local path = R.Path(from, goal, doors)
		local length = R.Length(path)
		t.eq(#trail, C.Notes, "base " .. n)
		local gap = nil
		for i, p in trail do
			local before = if i == 1 then from else trail[i - 1]
			local d = math.sqrt((p.X - before.X) ^ 2 + (p.Z - before.Z) ^ 2)
			if i == 1 then
				t.check(math.abs(d - math.sqrt(C.First ^ 2 + C.Sway ^ 2)) < 0.01, "a primeira na frente dele, um pouco para o lado")
			else
				gap = gap or d
				t.check(d > 8 and d <= (length - C.First - C.Last) / (C.Notes - 1) + 1, "base " .. n .. ": a " .. i .. " a " .. math.floor(d) .. " studs da outra")
			end
			t.check(math.sqrt(p.X ^ 2 + p.Z ^ 2) > 15, "nenhuma em cima do chafariz")
		end
		local last = trail[#trail]
		local rest = math.sqrt((last.X - goal.X) ^ 2 + (last.Z - goal.Z) ^ 2)
		t.check(math.abs(rest - C.Last) < 0.01, "a última perto do caixa")
		t.check(math.abs(last.Z) < math.abs(goal.Z), "e na frente dele, não atrás")
		slowest, quickest = math.max(slowest, length / C.Speed), math.min(quickest, length / C.Speed)
		-- quem anda pelo caminho pega todas, mesmo com a conferência do servidor pulando
		local got, last2 = 0, nil
		for d = 0, length, C.Speed * C.Check * 2 do
			local x, z = R.At(path, d)
			local at = { X = x, Z = z }
			for _, i in S.Sweep(trail, got, last2 or at, at, C.Reach) do
				got = S.Add(got, i)
			end
			last2 = at
		end
		t.eq(got, S.Full(), "base " .. n .. ": pegou todas andando")
	end
	t.check(C.Sway + 1 < C.Reach, "quem corre pelo meio, sem ziguezague, também pega todas")
	t.check(slowest <= 14 and quickest >= 8, "da base ao caixa em até 14 s: " .. slowest)

	-- a varrida: pega só o que falta, dentro do alcance, no trecho andado
	local row = { { X = 0, Z = 0 }, { X = 10, Z = 0 }, { X = 20, Z = 0 }, { X = 60, Z = 0 } }
	local function p(x, z)
		return { X = x, Z = z }
	end
	t.eq(table.concat(S.Sweep(row, 0, p(-2, 3), p(22, 3), 4), ","), "1,2,3")
	t.eq(table.concat(S.Sweep(row, S.Add(0, 2), p(-2, 3), p(22, 3), 4), ","), "1,3", "a que já pegou não conta de novo")
	t.eq(table.concat(S.Sweep(row, 0, p(-2, 5), p(22, 5), 4), ","), "", "passou longe")
	t.eq(table.concat(S.Sweep(row, 0, p(10, 1), p(10, 1), 4), ","), "2", "parado em cima")
	t.eq(S.Near(row, 0, p(10, 3)), 3)
	t.eq(S.Near(row, S.Add(0, 2), p(10, 0)), 10)
	t.eq(S.Near({}, 0, p(0, 0)), nil, "sem notas")

	-- o relógio da tela: elas nascem em onda, da perna dele até a loja, e somem ao pegar
	t.eq(S.Grow(1, -1), 0)
	t.eq(S.Grow(1, 99), 1)
	t.check(S.Grow(C.Notes, C.Look.Wave * 3) == 0, "a última espera a vez dela")
	local top = 0
	for i = 0, 100 do
		top = math.max(top, S.Grow(1, i / 100 * C.Look.Pop))
	end
	t.check(top > 1.02 and top < 1.4, "nasce com um pulinho")
	t.check(C.Look.Wave * C.Notes + C.Look.Pop < 1.6, "a trilha inteira acende depressa")
	-- o som sobe a cada nota, sem ficar fino demais
	t.eq(S.Pitch(1), C.Pitch.From)
	t.eq(S.Pitch(C.Notes), C.Pitch.To)
	for i = 2, C.Notes do
		t.check(S.Pitch(i) > S.Pitch(i - 1), "cada nota mais alta que a outra")
	end
	t.check(C.Pitch.To <= 1.8, "sem ficar fino demais")

	-- os textos, nos dois idiomas
	for _, key in { "TUT_1_NOTES", "HUD_TURBO", "START_TURBO_END" } do
		t.check(Strings.pt[key] and Strings.en[key], key .. " nos dois idiomas")
	end
	t.check(utf8.len(Strings.pt.HUD_TURBO) <= 6 and utf8.len(Strings.en.HUD_TURBO) <= 6, "cabe do lado do número")
end
