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

	-------------------------------------------------------------------
	-- a sessão no servidor (Game/Jail.Make): o malote nunca duplica e nunca some errado
	-------------------------------------------------------------------
	local Jail = t.require("ServerScriptService/Game/Jail")
	local CarryRules = t.require("ReplicatedStorage/Shared/CarryRules")
	local TICK = 0.05

	-- quem joga sem errar: a lista de toques da rodada (o mesmo que a tela mandaria)
	local function solve(round)
		local taps = {}
		if round.Kind == "Dig" then
			for _ = 1, 40 do
				local state = R.Play(round, taps, if #taps > 0 then taps[#taps].At + 0.01 else 0)
				if state.Won then
					break
				end
				table.insert(taps, { At = state.Ring.To, Down = true })
			end
		elseif round.Kind == "Saw" then
			local at = 0
			while at < round.Seconds do
				at += 0.05
				local state = R.Play(round, taps, at)
				if state.Won then
					break
				elseif state.Noise < 0.72 and (#taps == 0 or at - taps[#taps].At >= 0.1) then
					table.insert(taps, { At = at, Down = true })
				end
			end
		else
			local at = 0.1
			for _, w in round.Wakes do
				table.insert(taps, { At = at, Down = true })
				table.insert(taps, { At = w.Ear + 0.3, Down = false })
				at = w.Shut + 0.05
			end
			table.insert(taps, { At = at, Down = true })
		end
		return taps
	end

	-- o mundo de mentira: a conta de onde está cada dinheiro. O destino do malote é o de verdade (CarryRules.OnPolice)
	local function world()
		local w = { now = 1000, sent = {}, log = {}, rolls = {}, victim = { here = true, got = 0 }, lost = 0, shelf = 0, full = 0, malas = 0 }
		local function back(m, amount)
			local action = CarryRules.OnPolice(m)
			if action == "return_to_vault" and w.victim.here then
				w.victim.got += amount
			else
				w.lost += amount
				if action == "return_to_showcase" then
					w.shelf += 1
				end
			end
		end
		w.sys = Jail.Make({
			Now = function() return w.now end,
			Random = function() return table.remove(w.rolls, 1) or 0.37 end,
			Save = function(p) return p.save end,
			Ask = function(p) return { Racing = p.racing, Riding = p.riding, Delivered = p.delivered, Ready = p.ready ~= false } end,
			Same = function(p) return p.body == p.held end,
			Hold = function(p)
				if w.fail == "Hold" then error("de propósito") end
				p.held, p.jailed, p.place = p.body, true, "rua"
			end,
			Cell = function(p, n)
				if w.fail == "Cell" then error("de propósito") end
				p.place = "cela" .. n
			end,
			Where = function(n) return n end,
			Back = function(p) if p.body == p.held then p.place = "rua" end end,
			Sewer = function(p)
				if w.fail == "Sewer" then error("de propósito") end
				p.place = "bueiro"
				return "bueiro"
			end,
			Loose = function(p, escaped) p.jailed, p.held, p.hidden = false, nil, escaped end,
			Give = function(p, m)
				if w.fail == "Give" then error("de propósito") end
				if p.bag or w.fail == "Refuse" then return false end
				p.bag = m
				return true
			end,
			ReturnPart = function(_, m, rest) w.halves = (w.halves or 0) + 1; back(m, rest) end,
			Recover = function(p, m, leaving)
				w.full += 1
				if m.Mala then w.malas += 1; w.kept = leaving end
				back(m, m.Amount)
			end,
			Send = function(p, kind, data) table.insert(w.sent, { p = p, kind = kind, data = data }) end,
			Log = function(_, won, fields) table.insert(w.log, { won = won, how = fields.how }) end,
		})
		function w.join(over)
			local p = { body = {}, save = { Escapes = 0, Tries = 1, Last = "" }, delivered = 3 }
			for k, v in over or {} do p[k] = v end
			return p
		end
		function w.last(kind)
			for i = #w.sent, 1, -1 do
				if w.sent[i].kind == kind then return w.sent[i].data end
			end
			return nil
		end
		function w.run(seconds)
			for _ = 1, math.round(seconds / TICK) do
				w.now += TICK
				w.sys.Step(w.now)
			end
		end
		-- joga a rodada mandando cada toque na hora dele, como a tela; para quando o servidor disser que acabou
		function w.play(p, spoil)
			local view = w.last("In")
			local round = R.New(view.Kind, view.Seed, view.Easy, view.Seconds)
			local taps = solve(round)
			if spoil then
				spoil(taps, round)
			end
			local i = 1
			while w.last("Out") == nil and w.now < view.Start + view.Seconds + 2 do
				w.now += TICK
				while taps[i] and view.Start + taps[i].At <= w.now do
					w.sys.Tap(p, view.Id, taps[i].At, taps[i].Down)
					i += 1
				end
				w.sys.Step(w.now)
			end
			return view, w.last("Out")
		end
		-- o dinheiro que existe agora: o apreendido (enquanto há cela), o que está nas costas, o que voltou e o que se perdeu
		function w.total(p, held)
			return (if held then held else 0) + (if p.bag then p.bag.Amount else 0) + w.victim.got + w.lost
		end
		return w
	end
	local BAGS = {
		cofre = { Kind = "invasion", VictimId = 7, Amount = 1001, Level = 15, Flow = 5e6 },
		loja = { Kind = "shop", ShopId = "Mercadinho", Amount = 777 },
		vitrine = { Kind = "loot", ShopId = "Joalheria", Item = "RelogioOuro", Rarity = "Raro", Slot = 2, Round = 9, Amount = 640, Shine = "Ouro" },
	}
	local function bag(name, over)
		local m = table.clone(BAGS[name])
		m.PickedAt, m.PickPos, m.CarrierId = 5, "longe", 1
		for k, v in over or {} do m[k] = v end
		return m
	end

	-- escapou: a metade nas costas, com a marca e a mala; o resto para o dono, no mesmo instante
	for name in BAGS do
		for _, spoiled in { false, true } do
			for i, kind in KINDS do
				local w = world()
				w.rolls = { (i - 0.5) / 3, 0.21 }
				local p = w.join()
				local m = bag(name, { Mala = "Azul", MalaFor = 1 })
				t.check(w.sys.Seize(p, m), name .. ": prende")
				t.check(p.jailed and w.sys.IsJailed(p) and p.bag == nil, "preso, e sem nada nas costas")
				local slip = w.last("In").Bag
				t.check(slip.Kind == m.Kind and slip.Amount == m.Amount and slip.Level == m.Level and slip.Flow == m.Flow, name .. ": a tela sabe de que base era o dinheiro, para dizer quanto ele vale")
				w.run(J.Dark + 0.1)
				t.eq(p.place, "cela1"); t.eq(w.total(p), 0, "apreendido: ninguém recebeu nada ainda")
				-- um erro no caminho: a metade, sem o bônus
				local view, out = w.play(p, if spoiled then function(taps, round)
					if round.Kind == "Dig" then
						taps[1] = { At = 0.4, Down = true }
						for n = #taps, 2, -1 do taps[n] = nil end
						for _ = 1, 40 do
							local state = R.Play(round, taps, taps[#taps].At + 0.01)
							if state.Won then break end
							table.insert(taps, { At = state.Ring.To, Down = true })
						end
					elseif round.Kind == "Saw" then
						local fast = {}
						for n = 1, 9 do table.insert(fast, { At = n * 0.1, Down = true }) end
						local at = 1
						while at < round.Seconds do
							at += 0.05
							local state = R.Play(round, fast, at)
							if state.Won then break end
							if at > state.Stuck and state.Noise < 0.74 and at - fast[#fast].At >= 0.1 then table.insert(fast, { At = at, Down = true }) end
						end
						table.clear(taps)
						for n, one in fast do taps[n] = one end
					else
						taps[2].At = round.Wakes[1].Open + 0.3 -- demorou a soltar
						taps[3].At = round.Wakes[1].Shut + 0.05
					end
				end else nil)
				t.eq(view.Kind, kind); t.check(out ~= nil and out.Won == true, ("%s/%s: não escapou"):format(name, kind))
				t.eq(out.Clean, not spoiled, name .. "/" .. kind .. ": a fuga limpa é só de quem não errou")
				t.check(p.bag == nil, "o malote só sai na boca do bueiro")
				w.run(J.Leave + 0.1)
				local mine = math.floor(m.Amount * (if spoiled then 0.5 else 0.6) + 1e-6)
				t.eq(p.place, "bueiro"); t.eq(p.bag.Amount, mine); t.eq(out.Money, mine, "a tela mostra o que a pessoa levou")
				t.eq(p.bag.Escaped, true); t.eq(p.bag.Mala, "Azul"); t.eq(p.bag.MalaFor, 1); t.eq(p.bag.PickPos, nil, "a distância conta do bueiro")
				t.check(p.bag.PickedAt ~= nil and p.bag.PickedAt ~= 5, "o tempo do malote recomeça, sem sortear outra mala")
				t.eq(w.halves, 1); t.eq(w.full, 0)
				t.eq(w.total(p), m.Amount, name .. ": nem um real a mais, nem a menos")
				t.eq(m.Amount, BAGS[name].Amount, "o apreendido não é mexido"); t.eq(m.Escaped, nil)
				if name == "cofre" then
					t.eq(w.victim.got, m.Amount - mine, "o resto volta para o cofre da vítima")
				elseif name == "vitrine" then
					t.eq(w.shelf, 1, "o item volta para a vitrine, uma vez")
					t.eq(p.bag.Kind, "shop"); t.eq(p.bag.Item, nil); t.eq(p.bag.Slot, nil); t.eq(p.bag.Shine, nil); t.eq(p.bag.Plain, true, "o que sai é dinheiro, sem peça nem troféu")
					t.eq(CarryRules.OnPolice(p.bag), "vanish", "se a polícia pegar de novo, o item já voltou")
				end
				t.check(p.jailed, "parado enquanto a tampa pula")
				w.run(J.Out + 0.1)
				t.eq(p.jailed, false); t.eq(p.hidden, true, "a polícia não vê quem brotou"); t.eq(w.sys.IsJailed(p), false)
				t.eq(p.save.Escapes, 1); t.eq(p.save.Tries, 2); t.eq(p.save.Last, kind)
				-- e a segunda prisão com o mesmo malote é como sempre
				local again = p.bag
				p.bag = nil
				t.eq(w.sys.Seize(p, again), false, "malote que já fugiu não vai para a cadeia de novo")
			end
		end
	end

	-- o prêmio que a cela promete é o que a pessoa leva: o dinheiro tirado de uma base se converte pelo nível e pela renda de quem foi roubado, então a ficha vai inteira
	-- para a tela. Sem isso, o novato que roubou um rico lia "$7Qa" e recebia $900 (e o rico que roubou um novato, o contrário)
	do
		local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
		local FloorRules = t.require("ReplicatedStorage/Shared/FloorRules")
		local street = FloorRules.Bag(8, 6, 1)
		for name, m in {
			["cofre de um rico"] = { Kind = "invasion", VictimId = 7, Amount = 4e18, Level = 30, Flow = 3.5e17 },
			["cofre de um novato"] = { Kind = "invasion", VictimId = 7, Amount = 900, Level = 3, Flow = 8 },
			["o monte de um andar"] = { Kind = "invasion", VictimId = 7, Amount = street.Amount, Rate = street.Rate, Per = 1 / street.Amount, Floor = 8, Level = 30 },
		} do
			for _, level in { 5, 20 } do
				local w = world()
				local p = w.join()
				t.check(w.sys.Seize(p, m), name)
				local sheet = table.clone(w.last("In").Bag)
				sheet.Amount = (R.Split(sheet.Amount, false))
				local half = table.clone(m)
				half.Amount = (R.Split(m.Amount, false))
				t.eq(LevelRules.Bag(sheet, level), LevelRules.Bag(half, level), name .. ", na tela de quem está no nível " .. level)
			end
		end
		-- a foto da delegacia mostra o mesmo número, e a cela faz a conta com a ficha inteira
		t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Combat.luau"), "lost = if bag then LevelRules.Slip(bag) else nil", 1, true) ~= nil, "a foto leva a ficha inteira")
		local scene = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/JailScene.luau")
		t.check(string.find(scene, "local part = table.clone(bag)", 1, true) ~= nil and string.find(scene, "return LevelRules.Bag(part, ", 1, true) ~= nil, "e a cela não joga fora o resto dela")
	end

	-- não escapou: o tempo acabou, desistiu, saiu do jogo ou trocou de corpo, em qualquer hora: o malote inteiro para o destino de sempre, uma vez
	local ENDS = {
		tempo = function() end,
		desistiu = function(w, p) w.sys.Quit(p, w.last("In").Id) end,
		saiu = function(w, p) w.sys.OnPlayerRemoving(p); w.sys.OnPlayerRemoving(p) end,
		corpo = function(_, p) p.body = {} end,
	}
	for name in BAGS do
		for how, act in ENDS do
			for _, wait in { 0, 0.3, J.Dark + 0.2, J.Dark + J.Enter + 4 } do
				for _, here in { true, false } do
					local w = world()
					w.victim.here = here
					local p = w.join()
					local m = bag(name, { Mala = "Azul", MalaFor = 1 })
					w.sys.Seize(p, m)
					w.run(wait)
					act(w, p)
					w.run(25)
					w.sys.Quit(p, w.last("In").Id)
					w.sys.Tap(p, w.last("In").Id, 1, true)
					w.sys.OnPlayerRemoving(p)
					local tag = ("%s/%s aos %.1f s"):format(name, how, wait)
					t.eq(w.full, 1, tag .. ": o destino de sempre, uma vez só"); t.eq(w.halves, nil, tag); t.eq(p.bag, nil, tag)
					t.eq(w.total(p), m.Amount, tag .. ": a conta fecha"); t.eq(w.malas, 1, tag .. ": a mala volta para a vez dela"); t.eq(w.kept, how == "saiu", tag)
					t.eq(w.victim.got, if name == "cofre" and here then m.Amount else 0, tag); t.eq(w.shelf, if name == "vitrine" then 1 else 0, tag)
					t.eq(w.sys.IsJailed(p), false, tag); t.eq(p.save.Escapes, 0, tag); t.eq(#w.log, 1, tag .. ": um registro por prisão")
					t.eq(w.log[1].how, if how == "tempo" then "failed" elseif how == "desistiu" then "quit" else "left", tag)
					if how == "tempo" or how == "desistiu" then
						t.eq(p.place, "rua", tag .. ": volta para onde caiu"); t.eq(p.jailed, false, tag); t.eq(p.hidden, false, tag)
					end
				end
			end
		end
	end

	-- saiu ou trocou de corpo no meio da cena da fuga: como quem não escapou; depois de brotar, o malote já é dela e quem cuida é o Carry
	for _, how in { "saiu", "corpo" } do
		for _, rising in { false, true } do
			local w = world()
			local p = w.join()
			local m = bag("cofre")
			w.sys.Seize(p, m)
			w.run(J.Dark + 0.1)
			w.play(p)
			w.run(if rising then J.Leave + 0.1 else 1)
			ENDS[how](w, p)
			w.run(6)
			t.eq(w.full, if rising then 0 else 1, how); t.eq(p.bag ~= nil, rising, how); t.eq(w.total(p), m.Amount, how .. " na saída: a conta fecha")
			t.eq(w.sys.IsJailed(p), false)
		end
	end

	-- e no meio da cena de quem não conseguiu: o malote já foi, e não vai outra vez
	for _, how in { "saiu", "corpo" } do
		local w = world()
		local p = w.join()
		w.sys.Seize(p, bag("cofre"))
		w.run(J.Dark + J.Enter + 15 + J.Late + 0.3)
		t.check(w.full == 1 and w.sys.IsJailed(p), "ainda na cena curta")
		ENDS[how](w, p)
		w.run(4)
		t.eq(w.full, 1, how .. ": uma vez só"); t.eq(w.total(p), 1001, how); t.eq(w.sys.IsJailed(p), false); t.eq(#w.log, 1, how)
	end

	-- uma peça do jogo que falha não prende ninguém nem some com o malote
	for _, fail in { "Hold", "Cell", "Sewer", "Give", "Refuse" } do
		local w = world()
		local p = w.join()
		local m = bag("cofre")
		w.fail = fail
		local ok, took = pcall(w.sys.Seize, p, m)
		if fail == "Hold" then
			t.check(not ok and not w.sys.IsJailed(p), "sem corpo não prende: o Carry segue como sempre")
			t.eq(p.save.Tries, 1)
		else
			t.check(ok and took)
			w.run(J.Dark + 0.1)
			if fail ~= "Cell" then
				w.play(p)
			end
			w.run(J.Leave + J.Out + 0.2)
			t.eq(w.full, 1, fail .. ": volta inteiro"); t.eq(w.halves, nil, fail); t.eq(w.victim.got, m.Amount, fail); t.eq(p.bag, nil, fail)
			t.eq(p.jailed, false, fail); t.eq(w.sys.IsJailed(p), false, fail)
		end
	end

	-- quando vale, e quantos cabem
	do
		local w = world()
		for what, over in {
			["na corrida"] = { racing = true }, ["na roda"] = { riding = true }, ["antes da primeira entrega"] = { delivered = 0 }, ["dentro de uma casa"] = { ready = false },
		} do
			t.eq(w.sys.Seize(w.join(over), bag("loja")), false, what)
		end
		local lone = w.join()
		lone.save = nil
		t.eq(w.sys.Seize(lone, bag("loja")), false, "sem save")
		t.eq(w.sys.Seize(w.join(), bag("loja", { Escaped = true })), false, "malote de uma fuga")
		t.eq(w.sys.Seize(w.join(), bag("loja", { Amount = 1 })), false, "um real não se divide")
		for _, junk in { "nada", 5, { Amount = "x" }, { Amount = 0 / 0 }, { Amount = -40 } } :: { any } do
			t.eq(w.sys.Seize(w.join(), junk), false, "lixo não prende")
		end
		t.eq(#w.sent, 0, "e nada disso chega na tela")
		local people = {}
		for i = 1, J.Most do
			people[i] = w.join()
			t.check(w.sys.Seize(people[i], bag("loja")), "cela " .. i)
		end
		t.eq(w.sys.Seize(w.join(), bag("loja")), false, "delegacia cheia")
		t.eq(w.sys.Seize(people[1], bag("loja")), false, "já preso")
		w.run(J.Dark + 0.1)
		local cells = {}
		for i, p in people do
			t.check(cells[p.place] == nil, "duas pessoas na mesma cela"); cells[p.place] = true
			t.eq(p.save.Tries, 2); t.eq(i, i)
		end
		w.sys.Quit(people[3], w.sent[3].data.Id)
		t.check(w.sys.Seize(w.join(), bag("loja")), "a cela que esvaziou serve para o próximo")
	end

	-- a primeira prisão da vida é a fácil; a colher dá mais segundos; o desafio nunca repete
	do
		local w = world()
		local p = w.join({ save = { Escapes = 0, Tries = 0, Last = "" } })
		w.sys.Seize(p, bag("loja"))
		t.eq(w.last("In").Easy, true); t.eq(w.last("In").Seconds, 15)
		w.sys.Quit(p, w.last("In").Id)
		p.save.Escapes = 40
		local before = p.save.Last
		for i = 1, 12 do
			w.rolls = { (i % 5) / 5, 0.5 }
			t.check(w.sys.Seize(p, bag("loja")))
			t.eq(w.last("In").Easy, false); t.eq(w.last("In").Seconds, 18, "a colher de diamante dá 3 s"); t.check(w.last("In").Kind ~= before, "o mesmo desafio duas vezes seguidas")
			before = w.last("In").Kind
			w.sys.Quit(p, w.last("In").Id)
		end
		t.eq(p.save.Tries, 13)
		-- save velho ou estranho não quebra
		local odd = w.join({ save = { Escapes = "x", Tries = {}, Last = 4 } })
		t.check(w.sys.Seize(odd, bag("loja"))); t.eq(w.last("In").Escapes, 0)
	end

	-- a tela não manda em nada: toque impossível, número errado, depois da hora, e "ganhei" não existe
	do
		local w = world()
		w.rolls = { 0.1, 0.3 } -- a colher
		local p, other = w.join(), w.join()
		w.sys.Seize(p, bag("cofre"))
		local id = w.last("In").Id
		w.sys.Tap(p, id, 0.5, true)
		t.eq(w.last("Fix"), nil, "antes de chegar na cela ninguém ouve toque")
		w.run(J.Dark + J.Enter + 0.5)
		for _, at in { 5, -1, 0 / 0, "agora", {} } :: { any } do
			w.sys.Tap(p, id, at, true)
			t.check(w.last("Fix") ~= nil, "toque impossível passou: " .. tostring(at))
		end
		w.sys.Tap(p, id + 1, 0.4, true); w.sys.Tap(other, id, 0.4, true); w.sys.Tap(p, id, 0.4, "Won")
		-- cem toques no mesmo instante: vale um
		for _ = 1, 100 do
			w.sys.Tap(p, id, 0.45, true)
		end
		w.run(20)
		t.eq(w.last("Out").Won, false); t.eq(w.full, 1)
	end

	-- a chave chega com o tempo: ninguém precisa soltar para ganhar, e o último toque atrasado pela rede ainda conta
	do
		local w = world()
		w.rolls = { 0.99, 0.3 }
		local p = w.join()
		w.sys.Seize(p, bag("loja"))
		t.eq(w.last("In").Kind, "Key")
		local _, out = w.play(p)
		t.eq(out.Won, true); t.eq(out.Clean, true)
		local late = world()
		late.rolls = { 0.1, 0.3 }
		local q = late.join()
		late.sys.Seize(q, bag("loja"))
		local view = late.last("In")
		local round = R.New(view.Kind, view.Seed, view.Easy, view.Seconds)
		for _, tap in solve(round) do
			late.now = view.Start + tap.At + 0.5 -- meio segundo de rede ruim
			late.sys.Step(late.now)
			late.sys.Tap(q, view.Id, tap.At, true)
		end
		t.eq(late.last("Out").Won, true, "rede ruim não rouba a fuga")
	end

	-- Jail.Free: sai com a metade, sem contar como fuga
	do
		local w = world()
		local p = w.join()
		t.eq(w.sys.Free(p), false, "quem não está preso não tem o que pagar")
		w.sys.Seize(p, bag("cofre"))
		w.run(J.Dark + 1)
		t.eq(w.sys.Free(p), true); t.eq(w.sys.Free(p), false, "uma vez só")
		w.sys.Quit(p, w.last("In").Id)
		w.run(J.Leave + J.Out + 0.2)
		t.eq(p.bag.Amount, 500); t.eq(w.victim.got, 501); t.eq(p.save.Escapes, 0); t.eq(w.last("Out").Bail, true)
	end
end
