--[[
	A Delegacia da Avenida (Config.Jail): as contas da fuga (Shared/JailRules), a dificuldade simulada e a sessão do servidor (Game/Jail.Make) com
	relógio, corpos e malotes falsos. O corpo, a cela e o bueiro de verdade, no servidor do Roblox, são do tools/smoke/cadeia_check.py.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/JailRules")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local J = Config.Jail
	local KINDS = J.Kinds

	local function near(a, b, slack)
		return math.abs(a - b) < (slack or 1e-6)
	end

	-------------------------------------------------------------------
	-- os números
	-------------------------------------------------------------------
	t.eq(J.Seconds, 15, "o dono leu 15 segundos"); t.eq(J.Share, 0.5, "e metade do roubo"); t.eq(J.Vanish, 6)
	t.eq(J.Dig.Hits, 6); t.eq(J.Saw.Bars, 3); t.eq(J.Dig.Bend, 0.7); t.eq(J.Saw.Lock, 1); t.eq(J.Key.Warn, 0.5); t.eq(J.Key.Loss, 0.25)
	t.check(J.Leave <= 3 and J.Fail <= 3 and J.Enter <= 1.4, "cena curta: não precisa de PULAR")

	-- o desafio da vez: os três saem, nunca o mesmo duas vezes seguidas
	for _, last in { "", "Dig", "Saw", "Key" } do
		local seen = {}
		for i = 0, 99 do
			local kind = R.Pick(last, i / 100)
			t.check(table.find(KINDS, kind) ~= nil and kind ~= last, "desafio repetido ou que não existe")
			seen[kind] = (seen[kind] or 0) + 1
		end
		for _, kind in KINDS do
			t.check(kind == last or (seen[kind] or 0) >= 33, kind .. " sai pouco depois de " .. last)
		end
	end
	t.check(R.Pick("Dig", 1) ~= "Dig" and R.Pick("Dig", 0) ~= "Dig", "nas pontas do sorteio também")

	-- as colheres
	for n, want in { [0] = "Pau", [4] = "Pau", [5] = "Ferro", [14] = "Ferro", [15] = "Ouro", [39] = "Ouro", [40] = "Diamante", [900] = "Diamante" } do
		local index, spoon, left = R.Spoon(n)
		t.eq(spoon.Id, want, n .. " fugas"); t.eq(R.Time(n), 15 + index - 1, "cada colher dá um segundo")
		t.eq(left, if n < 5 then 5 - n elseif n < 15 then 15 - n elseif n < 40 then 40 - n else nil, "quantas faltam")
	end

	-- metade, 60% sem errar, e a soma é sempre o malote inteiro
	for _, amount in { 2, 3, 7, 999, 1000, 1234567, 8.5e12 + 1 } do
		for _, clean in { false, true } do
			local mine, rest = R.Split(amount, clean)
			t.eq(mine + rest, amount, "dinheiro criado ou perdido na divisão")
			t.check(mine == math.floor(mine) and mine >= 1 and mine <= amount * (if clean then 0.6 else 0.5) + 1e-3, "a parte de quem foge")
		end
	end
	t.eq(R.Split(1000, false), 500); t.eq(R.Split(1000, true), 600)

	-- quando vale
	local ask = { Escaped = false, Racing = false, Riding = false, Delivered = 3, Amount = 500, Free = true, Jailed = false }
	local function may(field, value)
		local q = table.clone(ask)
		if field then
			q[field] = value
		end
		return R.May(q)
	end
	t.check(may(), "preso com o malote: cadeia")
	t.check(not may("Escaped", true), "malote que já veio de uma fuga: como hoje"); t.check(not may("Racing", true)); t.check(not may("Riding", true))
	t.check(not may("Delivered", 0), "antes da primeira entrega da vida: como hoje"); t.check(not may("Free", false), "sem cela livre: como hoje")
	t.check(not may("Jailed", true), "já está preso"); t.check(not may("Amount", 1), "malote que não dá metade")

	-------------------------------------------------------------------
	-- os toques impossíveis
	-------------------------------------------------------------------
	local dig = R.New("Dig", 7, false)
	t.check(R.Accept(dig, {}, 1, true, 1), "um toque normal")
	t.check(R.Accept(dig, {}, 1, true, 0.99 + J.Tap.Behind), "atrasado pela rede, ainda vale"); t.check(not R.Accept(dig, {}, 1, true, 1.05 + J.Tap.Behind), "velho demais")
	t.check(R.Accept(dig, {}, 1, true, 1.01 - J.Tap.Ahead), "o relógio de quem joga pode estar um tico à frente"); t.check(not R.Accept(dig, {}, 1.05, true, 1 - J.Tap.Ahead), "do futuro")
	t.check(not R.Accept(dig, {}, -0.01, true, 0), "antes de começar"); t.check(not R.Accept(dig, {}, 15.01, true, 15.1), "depois de acabar")
	for _, junk in { "1", 0 / 0, math.huge, -math.huge, {}, false } :: { any } do
		t.check(not R.Accept(dig, {}, junk, true, 1), "lixo no lugar da hora")
	end
	for _, junk in { 1, "true", {} } :: { any } do
		t.check(not R.Accept(dig, {}, 1, junk, 1), "lixo no lugar do aperto")
	end
	t.check(not R.Accept(dig, {}, 1, nil, 1)); t.check(not R.Accept(dig, {}, 1, false, 1), "soltar não existe na colher")
	t.check(not R.Accept(dig, { { At = 2, Down = true } }, 1.9, true, 2), "fora de ordem")
	t.check(not R.Accept(dig, { { At = 2, Down = true } }, 2.05, true, 2.1), "mais de 12 por segundo"); t.check(R.Accept(dig, { { At = 2, Down = true } }, 2.084, true, 2.1), "12 por segundo passa")
	local held = R.New("Key", 7, false)
	t.check(not R.Accept(held, {}, 1, false, 1), "soltar sem ter apertado"); t.check(not R.Accept(held, { { At = 1, Down = true } }, 1.5, true, 1.5), "apertar duas vezes")
	t.check(R.Accept(held, { { At = 1, Down = true } }, 1.02, false, 1.1), "soltar logo depois pode"); t.check(not R.Accept(held, { { At = 1, Down = true }, { At = 1.02, Down = false } }, 1.05, true, 1.1), "e apertar de novo na mesma hora, não")

	-- um programa apertando sem parar não passa de 12 por segundo
	local flood = {}
	for i = 0, 15000 do
		if R.Accept(dig, flood, i / 1000, true, i / 1000) then
			table.insert(flood, { At = i / 1000, Down = true })
		end
	end
	t.check(#flood <= 15 * 12 + 1, "mais toques que o possível: " .. #flood)

	-------------------------------------------------------------------
	-- a colher
	-------------------------------------------------------------------
	local function same(a, b)
		t.eq(a.Won, b.Won); t.eq(a.Count, b.Count); t.eq(a.Errors, b.Errors); t.eq(a.Part, b.Part); t.eq(#a.Marks, #b.Marks)
	end
	for seed = 1, 60 do
		local r = R.New("Dig", seed, false)
		same(R.Play(R.New("Dig", seed, false), {}, 9), R.Play(r, {}, 9))
		local taps = {}
		for _ = 1, 6 do -- na mosca
			local ring = R.Play(r, taps, if #taps > 0 then taps[#taps].At + 0.01 else 0).Ring
			table.insert(taps, { At = ring.To, Down = true })
		end
		local s = R.Play(r, taps, r.Seconds)
		t.check(s.Won ~= nil and s.Errors == 0, "seis na mosca e não escapou"); t.eq(s.Won, taps[6].At); t.eq(s.Part, 1)
		t.check(s.Won < 12, "quem não erra sai com folga")
		t.check(R.Play(r, taps, s.Won - 0.01).Won == nil, "antes da hora ainda não")
	end
	local r = R.New("Dig", 11, false)
	local first = R.Play(r, {}, 0).Ring
	t.eq(R.Play(r, { { At = first.To - J.Dig.Window + 1e-6, Down = true } }, 5).Marks[1].Name, "Hit", "na beiradinha ainda vale")
	local miss = R.Play(r, { { At = first.To - J.Dig.Window - 0.01, Down = true } }, first.To)
	t.eq(miss.Marks[1].Name, "Miss"); t.eq(miss.Errors, 1); t.check(near(miss.Ring.From, first.To - J.Dig.Window - 0.01 + 0.7), "errou: o anel seguinte só vem 0,7 s depois")
	t.eq(R.Play(r, { { At = first.To - 0.3, Down = true }, { At = first.To - 0.1, Down = true } }, first.To).Errors, 1, "tocar com a colher torta não erra outra vez")
	local idle = R.Play(r, {}, 15)
	t.eq(idle.Errors, 0, "deixar o anel passar não é erro"); t.eq(idle.Count, 0); t.check(#idle.Marks > 6)

	-------------------------------------------------------------------
	-- o serrote
	-------------------------------------------------------------------
	local function steady(round, rate, till) -- um toque a cada 1/rate segundos
		local taps = {}
		for i = 0, math.floor((till or round.Seconds) * rate) do
			table.insert(taps, { At = i / rate, Down = true })
		end
		return R.Play(round, taps, round.Seconds), taps
	end
	local mash, calm = 0, 0
	for seed = 1, 60 do
		mash += if steady(R.New("Saw", seed, false), 11.9).Won then 1 else 0
		local s = steady(R.New("Saw", seed, false), 2.3)
		calm += if s.Won and s.Errors == 0 then 1 else 0
	end
	t.check(mash <= 3, "apertar sem parar não serra a grade: " .. mash .. " de 60"); t.check(calm >= 54, "no ritmo certo serra sem acordar ninguém: " .. calm .. " de 60")
	r = R.New("Saw", 5, false)
	local s, taps = steady(r, 11.9, 1.5)
	t.check(s.Errors >= 1, "pressa acorda o Sargento")
	local red
	for _, m in s.Marks do
		if m.Name == "Red" then
			red = m
			break
		end
	end
	local before, during, after = 0, 0, 0
	for _, m in s.Marks do
		if m.Name == "Cut" then
			if m.At < red.At then before += 1 elseif m.At < red.At + J.Saw.Lock then during += 1 else after += 1 end
		end
	end
	t.check(before > 0 and during == 0, "travado, o toque não serra")
	t.check(near(R.Play(r, taps, red.At + 0.5).Stuck, red.At + 1), "trava 1 s")
	t.check(near(R.Play(r, { taps[1] }, 9).Noise, 0), "o barulho desce sozinho até zero")
	local loud = r.Snores[1]
	local quiet = R.Play(r, { { At = loud[1] + 0.1, Down = true } }, loud[1] + 0.1).Noise
	t.check(quiet < J.Saw.Up * J.Saw.Grain[2] * J.Saw.Muffle + 1e-9, "o ronco abafa o serrote")

	-------------------------------------------------------------------
	-- a chave do cachorro
	-------------------------------------------------------------------
	for seed = 1, 60 do
		r = R.New("Key", seed, false)
		local wakes = r.Wakes
		for i, w in wakes do
			t.check(near(w.Open - w.Ear, 0.5) and w.Shut > w.Open and (i == 1 or w.Ear > wakes[i - 1].Shut + 1), "orelha, olho, cochilo")
		end
		-- sempre segurando: a primeira olhada pega, e tem de soltar e apertar de novo
		s = R.Play(r, { { At = 0, Down = true } }, 15)
		t.check(s.Won == nil and s.Errors == 1 and not s.Holding, "segurar sem parar não pega a chave")
		t.check(near(s.Reach, math.max(0, (wakes[1].Open + J.Key.Grace) / J.Key.Reach - 0.25), 1e-6), "perde um quarto")
		t.eq(R.Play(r, { { At = 0, Down = true } }, wakes[1].Open + 0.2).Eye, "Open"); t.eq(R.Play(r, {}, wakes[1].Ear + 0.1).Eye, "Ear"); t.eq(R.Play(r, {}, 0.1).Eye, "Shut")
		-- soltando no aviso: nenhuma bronca
		taps = { { At = 0, Down = true } }
		for _, w in wakes do
			table.insert(taps, { At = w.Ear + 0.3, Down = false })
			table.insert(taps, { At = w.Shut + 0.1, Down = true })
		end
		s = R.Play(r, taps, 15)
		t.check(s.Won ~= nil and s.Errors == 0, "soltou sempre a tempo e não escapou")
		-- uma bronca por olhada
		s = R.Play(r, { { At = 0, Down = true }, { At = wakes[1].Open + 0.2, Down = false }, { At = wakes[1].Open + 0.3, Down = true } }, wakes[1].Shut - 0.01)
		t.eq(s.Errors, 1, "apertar de novo com ele olhando não perde outra vez"); t.check(s.Caught)
		s = R.Play(r, { { At = 0, Down = true }, { At = wakes[1].Open + 0.2, Down = false }, { At = wakes[1].Open + 0.3, Down = true } }, wakes[1].Shut + 0.5)
		t.check(s.Holding and s.Reach > (wakes[1].Open + J.Key.Grace) / J.Key.Reach - 0.25 + 0.05, "e quando o olho fecha a vara volta a andar")
		s = R.Play(r, { { At = wakes[1].Open + 0.2, Down = true } }, wakes[1].Open + 0.3)
		t.eq(s.Errors, 1, "apertar com o olho aberto também leva bronca"); t.eq(s.Reach, 0, "nunca menos que nada")
	end

	-------------------------------------------------------------------
	-- a dificuldade, com gente de mentira (o quanto erra a hora, o quanto demora a reagir, as distrações)
	-------------------------------------------------------------------
	local NEW = { Off = 0.085, Late = 0.02, Slip = 0.12, React = 0.32, Spread = 0.1, Miss = 0.2, Rate = 3.6, Mash = 0.2, Stop = 0.8 } -- quem joga pela primeira vez
	local OLD = { Off = 0.045, Late = 0.005, Slip = 0.02, React = 0.25, Spread = 0.05, Miss = 0.04, Rate = 4.5, Mash = 0.02, Stop = 0.74 } -- quem já pegou o jeito
	local function bell(rng) -- um número em volta de zero, do jeito do sino
		return math.sqrt(-2 * math.log(1 - rng:NextFloat())) * math.cos(2 * math.pi * rng:NextFloat())
	end
	local PLAYER = {}
	function PLAYER.Dig(round, who, rng)
		local list, from = {}, 0
		while true do
			local state = R.Play(round, list, from)
			local ring = state.Ring
			if state.Won or not ring or ring.To > round.Seconds + 1 then
				return state
			end
			local at = if rng:Chance(who.Slip) then ring.To - 0.2 - 0.3 * rng:NextFloat() else ring.To + who.Late + who.Off * bell(rng)
			at = math.max(at, ring.From + 0.05)
			if at > round.Seconds then
				return R.Play(round, list, round.Seconds)
			end
			table.insert(list, { At = at, Down = true })
			from = at
		end
	end
	function PLAYER.Saw(round, who, rng)
		local list, at, mashing = {}, 0.4, 0
		while at <= round.Seconds do
			-- vê o medidor com atraso; no vermelho ou perto dele, espera; de vez em quando se empolga
			local seen = R.Play(round, list, math.max(0, at - 0.15))
			local state = R.Play(round, list, at)
			if state.Won then
				return state
			end
			if mashing > 0 then
				mashing -= 1
			elseif rng:Chance(who.Mash / who.Rate) then
				mashing = 4
			end
			if state.Stuck > at then
				at = state.Stuck + 0.2 * rng:NextFloat() + 0.1
			elseif mashing > 0 or seen.Noise < who.Stop + 0.08 * bell(rng) then
				table.insert(list, { At = at, Down = true })
				at += math.max(0.09, 1 / (if mashing > 0 then 7 else who.Rate) * (1 + 0.2 * bell(rng)))
			else
				at += 0.08
			end
		end
		return R.Play(round, list, round.Seconds)
	end
	function PLAYER.Key(round, who, rng)
		local list, at = {}, 0.4
		for _, w in round.Wakes do
			if w.Ear > at then
				table.insert(list, { At = at, Down = true })
				-- reage ao aviso; distraído, só solta depois de ver o olho
				local off = (if rng:Chance(who.Miss) then w.Open else w.Ear) + math.max(0.15, who.React + who.Spread * bell(rng))
				table.insert(list, { At = off, Down = false })
				at = math.max(w.Shut, off) + math.max(0.12, who.React + who.Spread * bell(rng))
			end
		end
		table.insert(list, { At = at, Down = true })
		local good = {}
		for _, one in list do
			if one.At <= round.Seconds then
				table.insert(good, one)
			end
		end
		return R.Play(round, good, round.Seconds)
	end
	local function rate(kind, who, easy, seconds)
		local rng, won, clean, n = Rng.new(4242, 9), 0, 0, 160
		for seed = 1, n do
			local state = PLAYER[kind](R.New(kind, seed * 13, easy, seconds), who, rng)
			won += if state.Won then 1 else 0
			clean += if state.Won and state.Errors == 0 then 1 else 0
		end
		return won / n, clean / n
	end
	local sum = 0
	for _, kind in KINDS do
		local new, newClean = rate(kind, NEW, false)
		sum += new / #KINDS
		t.check(new >= 0.6 and new <= 0.84, ("%s: quem joga pela primeira vez escapa %.0f%% (pedido: umas 7 em 10)"):format(kind, new * 100))
		t.check(newClean < 0.6, ("%s: fuga limpa fácil demais: %.0f%%"):format(kind, newClean * 100))
		local easy = rate(kind, NEW, true)
		t.check(easy >= 0.95, ("%s: a primeira prisão da vida tem de ser bem fácil: %.0f%%"):format(kind, easy * 100))
		local old, oldClean = rate(kind, OLD, false)
		t.check(old >= 0.93 and oldClean >= 0.45, ("%s: quem treina escapa quase sempre: %.0f%% (limpa %.0f%%)"):format(kind, old * 100, oldClean * 100))
		t.check(rate(kind, NEW, false, 18) > new + 0.05, kind .. ": os 3 s da colher de diamante têm de fazer diferença")
	end
	t.check(sum >= 0.66 and sum <= 0.8, ("no geral, umas 7 em 10: %.0f%%"):format(sum * 100))
end
