-- A chuva de notas (Shared/NoteRules, Config.NoteRain): as contas que o servidor e a tela dividem
return function(t)
	local N = t.require("ReplicatedStorage/Shared/NoteRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.NoteRain

	-- a marca: um bit por nota, cada uma conta uma vez, e um número estranho vale "nenhuma"
	local mask = 0
	for i = 1, C.Most do
		t.check(not N.Has(mask, i), "ainda não pegou a " .. i)
		mask = N.Add(mask, i)
		t.check(N.Has(mask, i), "pegou a " .. i)
		t.eq(N.Add(mask, i), mask, "de novo não conta")
		t.eq(N.Left(mask, C.Most), C.Most - i)
	end
	t.eq(N.Add(3, C.Most + 1), 3, "nota que não existe")
	for _, odd in { -1, 0 / 0, math.huge, "x", {} } do
		t.eq(N.Left(odd, 5), 5, "marca estranha não quebra")
	end
	t.check(C.Most <= 30, "cabe num número de bits")

	-- repartir: dinheiro inteiro, somando exatamente o total, e nenhuma vale mais que 1 a mais que a outra
	for _, case in { { 120, 14 }, { 1500, 14 }, { 40000, 14 }, { 3, 14 }, { 0, 5 }, { 99.9, 7 }, { -5, 3 } } do
		local list = N.Split(case[1], case[2])
		local sum, least, most = 0, math.huge, 0
		for _, v in list do
			sum += v
			least, most = math.min(least, v), math.max(most, v)
			t.eq(v, math.floor(v), "dinheiro inteiro")
		end
		t.eq(#list, case[2])
		t.eq(sum, math.max(math.floor(case[1]), 0), "soma o total")
		t.check(most - least <= 1, "repartido por igual")
	end

	-- onde caem: no anel pedido, longe uma da outra, fora do lugar proibido, e diferente para cada pessoa
	for seed = 0, 30 do
		local spots = N.Spread({ X = 40, Z = -5, Count = 17, Inner = 3, Outer = 17, Seed = seed, Free = function(x, z)
			return not (x < 42 and math.abs(z + 8) < 4)
		end })
		t.eq(#spots, 17, "cabem todas")
		for i, p in spots do
			local r = math.sqrt((p.X - 40) ^ 2 + (p.Z + 5) ^ 2)
			t.check(r >= 2.99 and r <= 17.01, "no anel")
			t.check(not (p.X < 42 and math.abs(p.Z + 8) < 4), "fora do carro")
			for j = 1, i - 1 do
				local q = spots[j]
				t.check(math.sqrt((p.X - q.X) ^ 2 + (p.Z - q.Z) ^ 2) >= C.Gap * 0.8 - 0.01, "uma longe da outra")
			end
		end
	end
	local a, b = N.Spread({ X = 0, Z = 0, Count = 5, Inner = 3, Outer = 12, Seed = 1 }), N.Spread({ X = 0, Z = 0, Count = 5, Inner = 3, Outer = 12, Seed = 2 })
	t.check(math.abs(a[1].X - b[1].X) + math.abs(a[1].Z - b[1].Z) > 0.5, "outra pessoa, outro desenho")
	t.eq(#N.Spread({ X = 0, Z = 0, Count = 9, Inner = 1, Outer = 9, Free = function()
		return false
	end }), 0, "sem lugar, sem nota (e sem travar)")
	t.eq(#N.Spread({ X = 0, Z = 0, Count = 99, Inner = 1, Outer = 60 }), C.Most, "nunca mais que o Most")

	-- só vale depois de encostar no chão, e o caminho inteiro entre duas conferências conta
	local points = { { X = 0, Z = 0 }, { X = 10, Z = 0 }, { X = 20, Z = 0 } }
	local from, to = { X = -5, Z = 1 }, { X = 25, Z = 1 }
	t.eq(#N.Sweep(points, 0, from, to, 3, 0.1), 0, "ainda no ar")
	t.eq(#N.Sweep(points, 0, from, to, 3, N.Lands(3)), 3, "varreu as três")
	t.eq(#N.Sweep(points, N.Add(0, 2), from, to, 3, 5), 2, "a paga não volta")
	t.eq(#N.Sweep(points, 0, from, from, 3, 5), 0, "parado longe")
	t.check(N.Lands(1, true) > N.Lands(1), "do céu demora mais")

	-- o tamanho: nasce, fica inteira, pisca no fim e some
	t.eq(N.Size(0, 1, 20), 0)
	t.check(math.abs(N.Size(5, 3, 20) - 1) < 1e-6, "inteira")
	local small, big = 2, 0
	for k = 0, 30 do
		local s = N.Size(16.5 + k * 0.1, 1, 20)
		small, big = math.min(small, s), math.max(big, s)
	end
	t.check(small < 0.8 and big > 0.97, "pisca quando está acabando")
	t.eq(N.Size(20, 1, 20), 0, "acabou")
	t.check(C.Seconds >= 15 and C.Seconds <= 20, "dá tempo de correr até elas")
	t.check(N.Pitch(1, 14) < N.Pitch(14, 14), "o som sobe")
	t.eq(N.Pitch(1, 1), Config.Start.Pitch.From, "uma nota só não divide por zero")
end
