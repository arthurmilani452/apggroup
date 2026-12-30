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
	t.eq(S.Speed(F.WalkSpeed(0), save(3)), C.Speed, "roubou: corre para casa no turbo")
	t.check(S.Speed(F.WalkSpeed(0), save(0)) == 24 and S.Speed(F.WalkSpeed(0), save(2)) == 24, "antes do primeiro roubo, o passo de sempre: um esbarrão não tira ninguém de perto do caixa")
	t.eq(S.Speed(F.WalkSpeed(80), save(3)), 72, "quem já corre mais continua correndo mais")
	t.eq(S.Speed(F.WalkSpeed(0), save(4, 1)), 24, "depois da entrega, a de sempre")
	t.eq(S.Speed(F.WalkSpeed(0), nil), 24)
	t.check(C.Speed > F.WalkSpeed(30) and C.Speed < F.WalkSpeed(Config.Treadmill.MaxLevel), "um gosto da esteira boa, sem passar da melhor")
	t.check(C.Speed > 36 and C.Speed > 1.5 * F.WalkSpeed(0), "e corre mais que na versão de 24/12 (36), bem acima de quem ainda não treinou: a queda se sente")

	-- as notas: só no passo 3 (roubou e volta para casa) e enquanto sobra alguma
	t.check(not S.Notes(save(0)) and not S.Notes(save(1)) and not S.Notes(save(2, 0, 5)), "ele já nasce na frente do caixa: nada a seguir até roubar")
	t.check(S.Notes(save(3)) and S.Notes(save(3, 0, 5)), "com o malote na mão elas mostram a casa")
	t.check(not S.Notes(save(3, 1)) and not S.Notes(save(4)) and not S.Notes(nil), "nem para quem não é novo")
	t.check(not S.Notes(save(3, 0, S.Full())), "pegou todas")
	t.check(S.Homeward(save(3, 0, S.Full())) and not S.Homeward(save(2)) and not S.Homeward(save(3, 1)), "a volta para casa, com ou sem notas")

	-- ele nasce dentro da loja do tutorial, entre o balcão e a porta, de frente para o caixa e já ao alcance do botão de roubar
	local born, side = S.Born()
	local at, shopSide = HB.Find(T.TargetShop).At, Config.Shops[T.TargetShop].Side
	t.eq(born.X, at.X, "bem na frente do caixa")
	t.eq(side, shopSide, "virado para ele")
	local gap = (at.Z - born.Z) * side
	t.check(gap >= 5 and gap <= 20, "do lado de cá do balcão (a frente dele fica a 3 do caixa) e com a loja nas costas: " .. gap)
	t.check(math.sqrt(gap ^ 2 + 5.6 ^ 2) + 0.5 < t.require("ReplicatedStorage/Shared/ShopBook").PromptDistance(T.TargetShop), "o botão já aparece: o meio do caixa fica 5,6 acima do meio do corpo")
	t.check((born.Z - 37 * side) * side > Config.Opening.Eye.Back, "a câmera do jogo cabe entre ele e a parede da frente")

	-- a base de presente: só quem ainda está no primeiro nível, e o presente é um nível só
	local P = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local gifted = { Farm = 1, Wallet = 100, Parts = 0, Tutorial = 3, Stats = { Delivered = 1 } }
	t.check(S.Gift(gifted) and S.Gift({}), "primeira entrega")
	t.eq(P.Grant(gifted), T.FarmLevel)
	t.check(gifted.Farm == T.FarmLevel and gifted.Wallet == 100, "a base sobe e a carteira fica igual")
	t.check(not S.Gift(gifted) and not S.Gift({ Farm = 7 }) and not S.Gift(nil), "nunca de novo")
	t.eq(S.Left(0), C.Notes)
	-- chegou em casa: as que ficaram no chão também são dele. Com todas ou com nenhuma, a primeira entrega deixa o mesmo na carteira
	t.eq(S.Rest(0), C.Notes * C.Value, "não pegou nenhuma")
	t.eq(S.Rest(S.Add(S.Add(0, 1), 5)), (C.Notes - 2) * C.Value, "pegou duas")
	t.eq(S.Rest(S.Full()), 0, "pegou todas: nada a mais")
	t.eq(S.Rest(nil), C.Notes * C.Value)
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

	-- o caminho das 7 bases: as notas em fila, no mesmo passo, da frente dele até perto do portão
	local doors = R.AllDoors()
	local slowest, quickest = 0, math.huge
	for n, angle in Config.Map.PlotAngles do
		local a, r = math.rad(angle), Config.Map.PlotRadius - 24 -- onde ele nasce, na frente da casa
		local from, goal = born, { X = r * math.cos(a), Z = r * math.sin(a) } -- da loja até onde ele entra em casa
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
		t.check(rest <= C.Last + 0.01 and rest > C.Last * 0.6, "base " .. n .. ": a última perto do portão: " .. rest)
		t.check(math.sqrt(last.X ^ 2 + last.Z ^ 2) < Config.Map.PlotRadius - Config.Map.PlotDepth / 2, "base " .. n .. ": e do lado de fora dele: passou do portão, entregou, e ela sumiria")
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
	t.check(slowest <= 14 and quickest >= 3, "do caixa até a casa em até 14 s: " .. slowest .. " e " .. quickest)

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

	-- o relógio da tela: elas nascem em onda, da perna dele até a casa, e somem ao pegar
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
	for _, key in { "TUT_3_NOTES", "HUD_TURBO", "START_TURBO_END" } do
		t.check(Strings.pt[key] and Strings.en[key], key .. " nos dois idiomas")
	end
	t.check(utf8.len(Strings.pt.HUD_TURBO) <= 6 and utf8.len(Strings.en.HUD_TURBO) <= 6, "cabe do lado do número")
end
