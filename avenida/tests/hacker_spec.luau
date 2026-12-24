-- Portas trancadas (Config.Hacker, Shared/HackRules): os números, as três rodadas, quem está dentro e quanto rende por minuto
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/HackRules")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local LootRules = t.require("ReplicatedStorage/Shared/LootRules")
	local H = Config.Hacker

	-- o combinado com o dono: 2, 3 e 4 pistões, um desafio diferente em cada loja; loja pequena e zonas 1 e 2 sem tranca
	local want = { Posto = { 2, "Dial", 3 }, Eletronicos = { 3, "Lights", 4 }, Joalheria = { 4, "Wires", 5 } }
	local count = 0
	for id, def in H.Shops do
		count += 1
		local w = want[id]
		t.check(w ~= nil, id .. " não devia ter tranca")
		t.eq(def.Pistons, w[1], id .. ": pistões")
		t.eq(def.Game, w[2], id .. ": desafio")
		t.eq(Config.Shops[id].Zone, w[3], id .. ": zona")
		for _, list in H[def.Game] :: any do
			t.check(type(list) ~= "table" or #list == def.Pistons, id .. ": um número por pistão")
		end
	end
	t.eq(count, 3)
	for id in Config.SmallShops do
		t.eq(R.Of(id), nil, id .. " fica de porta aberta")
	end
	t.eq(R.Of("Pastelaria"), nil)
	t.eq(R.Of("Quiosque"), nil)
	t.eq(R.Of(nil), nil)
	t.check(H.Open >= 60 and H.Open <= 90, "aberta entre 60 e 90 s")
	t.check(H.Leave > 8 + Config.Robbery.DistanceSlack, "quem começou na borda do E não pode já nascer longe demais")

	local function near(a, b)
		return math.abs(a - b) < 1e-9
	end

	-- Posto: o ponteiro
	for seed = 1, 300 do
		for level = 1, 2 do
			local r = R.New("Dial", level, Rng.new(seed), 100)
			t.eq(r.Total, H.Dial.Hits[level])
			t.eq(#r.Bands, r.Total)
			t.check(near(r.Start, 100 + H.Lead) and near(r.Stop, r.Start + H.Dial.Seconds))
			local half = H.Dial.Band[level] / 2
			for i, c in r.Bands do
				t.check(c - half > 0 and c + half < 1, "a faixa cabe no mostrador")
				t.check(i == 1 or math.abs(c - r.Bands[i - 1]) > 2 * half, "duas faixas no mesmo lugar")
			end
		end
	end
	local r = R.New("Dial", 1, Rng.new(3), 100)
	t.check(near(R.Pointer(r, r.Start), 0) and near(R.Pointer(r, r.Start + 1.25), 1) and near(R.Pointer(r, r.Start + 2.5), 0), "vai e volta")
	t.check(near(R.Pointer(r, r.Start - 5), 0), "antes de valer fica parado")
	-- a hora em que o ponteiro passa no meio da faixa `c`, depois de `from`
	local function when(round, c, from)
		local sweep = H.Dial.Sweep[round.Level]
		for lap = 0, 40 do
			for _, x in { lap * 2 + c, lap * 2 + 2 - c } do
				local at = round.Start + x * sweep
				if at >= from then
					return at
				end
			end
		end
		error("não passa")
	end
	local at = when(r, r.Bands[1], r.Start + 0.2)
	t.eq(R.Answer(r, 1, at, nil, at + 0.1), "next", "acertou a primeira, com 0,1 s de rede")
	t.eq(R.Answer(r, 1, at, nil, at + 0.12), "stale", "a mesma batida de novo não conta nem erra")
	t.eq(R.Answer(r, 2, at + 0.05, nil, at + 0.2), "stale", "toque duplo")
	local at2 = when(r, r.Bands[2], at + 0.3)
	t.eq(R.Answer(r, 2, at2, nil, at2 + 0.05), "won")
	t.eq(R.Answer(r, 2, at2, nil, at2 + 0.06), "stale", "depois de vencer nada mais conta")
	r = R.New("Dial", 1, Rng.new(4), 100)
	local far = if r.Bands[1] > 0.5 then 0.02 else 0.98
	local miss = when(r, far, r.Start + 0.1)
	t.eq(R.Answer(r, 1, miss, nil, miss + 0.05), "wrong", "fora da faixa")
	r = R.New("Dial", 1, Rng.new(5), 100)
	t.eq(R.Answer(r, 1, r.Start - 0.3, nil, r.Start), "stale", "antes de valer")
	t.eq(R.Answer(r, 1, 108, nil, 105), "stale", "hora do futuro (cliente modificado)")
	t.eq(R.Answer(r, 1, 103, nil, 105), "stale", "hora velha demais")
	t.eq(R.Answer(r, 1, r.Stop + 0.1, nil, r.Stop + 0.2), "late")

	-- Eletrônicos: as luzes
	for seed = 1, 300 do
		for level = 1, 3 do
			local s = R.New("Lights", level, Rng.new(seed), 50)
			t.eq(#s.Order, H.Lights.Length[level])
			for i, pad in s.Order do
				t.check(pad >= 1 and pad <= H.Lights.Pads and pad % 1 == 0)
				t.check(pad ~= s.Order[i - 1], "a mesma luz duas vezes seguidas")
			end
			t.check(near(s.Stop - R.ShownAt(s), H.Lights.Seconds), "o tempo só conta depois das luzes")
		end
	end
	local s = R.New("Lights", 1, Rng.new(9), 50)
	t.eq(R.Answer(s, 1, s.Order[1], nil, 50.5), "stale", "antes de as luzes acabarem não vale")
	local now = R.ShownAt(s) + 0.5
	t.eq(R.Answer(s, 1, s.Order[1], nil, now), "next")
	t.eq(R.Answer(s, 2, s.Order[2], nil, now + 0.3), "next")
	t.eq(R.Answer(s, 3, s.Order[3], nil, now + 0.6), "won")
	s = R.New("Lights", 1, Rng.new(9), 50)
	t.eq(R.Answer(s, 1, s.Order[1] % 4 + 1, nil, now), "wrong")
	t.eq(s.Done, true)

	-- Joalheria: os fios
	for seed = 1, 300 do
		for level = 1, 4 do
			local w = R.New("Wires", level, Rng.new(seed), 10)
			local n = H.Wires.Count[level]
			t.eq(#w.Top, n)
			t.eq(#w.Bottom, n)
			local seen, crossed = {}, false
			for i, k in w.Top do
				t.check(k >= 1 and k <= H.Wires.Kinds and not seen[k], "tipo repetido")
				seen[k] = true
				t.check(table.find(w.Bottom, k) ~= nil, "fio sem par")
				crossed = crossed or w.Bottom[i] ~= k
			end
			t.check(crossed, "todos em pé: não é desafio")
		end
	end
	local w = R.New("Wires", 1, Rng.new(2), 10)
	t.eq(R.Answer(w, 1, 9, 1, 12), "bad", "fio que não existe")
	t.eq(R.Answer(w, 1, 1, nil, 12), "bad", "sem o encaixe")
	t.eq(R.Answer(w, 1, 1, table.find(w.Bottom, w.Top[1]), 12), "next")
	t.eq(R.Answer(w, 2, 1, table.find(w.Bottom, w.Top[1]), 12.1), "stale", "fio já ligado")
	t.eq(R.Answer(w, 2, 3, table.find(w.Bottom, w.Top[3]), 12.3), "next", "em qualquer ordem")
	t.eq(R.Answer(w, 3, 2, table.find(w.Bottom, w.Top[2]), 12.6), "won")
	w = R.New("Wires", 1, Rng.new(2), 10)
	t.eq(R.Answer(w, 1, 1, table.find(w.Bottom, w.Top[2]), 12), "wrong")

	-- lixo e tempo, iguais nos três
	for kind, a in { Dial = 100.9, Lights = 1, Wires = 1 } do
		local x = R.New(kind, 1, Rng.new(1), 100, H.First)
		t.check(near(x.Seconds, H[kind].Seconds + H.First), "a primeira vez dá mais tempo")
		for _, junk in { 0 / 0, math.huge, "1", {}, true } do
			t.eq(R.Answer(x, junk, a, 1, 101), "bad")
			t.eq(R.Answer(x, 1, junk, 1, 101), "bad")
			t.eq(R.Answer(x, 1, a, junk, 101), "bad")
		end
		t.eq(R.Answer(x, 7, a, 1, 101), "stale", "passo que não é o da vez")
		t.eq(x.Done, false)
		t.eq(R.Late(x, x.Stop + H.Slack - 0.01), false)
		t.eq(R.Late(x, x.Stop + H.Slack + 0.01), true)
		t.eq(R.Answer(x, 1, a, 1, x.Stop + H.Slack + 0.01), "late")
		t.eq(R.Late(x, x.Stop + 50), false, "já acabou: não acaba duas vezes")
		local view = R.View(x)
		t.eq(view.total, x.Total)
		t.eq(view.kind, kind)
	end

	-- quem está dentro: a porta, o salão, a rua, o telhado e os fundos
	t.eq(R.Zone(0, -3, 0), "door")
	t.eq(R.Zone(5, -3, 3), "door")
	t.eq(R.Zone(0, -3, -10), "in")
	t.eq(R.Zone(40, -3, -60), "in")
	t.eq(R.Zone(0, -3, 8), "out")
	t.eq(R.Zone(20, -3, 0), "out", "na calçada, ao lado da porta")
	t.eq(R.Zone(0, 16, -30), "out", "no telhado")
	t.eq(R.Zone(0, -3, -80), "out", "atrás do prédio")
	t.eq(R.Zone(50, -3, -30), "out", "do lado do prédio")
	t.eq(R.Pass(false, "in", true), true, "aberta: qualquer um")
	t.eq(R.Pass(false, "in", false), false, "apareceu lá dentro com a porta trancada")
	t.eq(R.Pass(false, "door", false), false)
	t.eq(R.Pass(true, "in", false), true, "ficou lá dentro: pode continuar e sair")
	t.eq(R.Pass(true, "door", false), true, "saindo")
	t.eq(R.Pass(true, "out", false), false, "saiu: não entra mais")

	-- o prêmio: por pistão que a própria pessoa baixou, nunca mais que os da porta
	t.eq(R.Prize("Posto", 1500, 0), 1500, "quem só aproveitou a porta ganha o de sempre")
	t.eq(R.Prize("Posto", 1500, 1), 1650)
	t.eq(R.Prize("Posto", 1500, 2), 1800)
	t.eq(R.Prize("Posto", 1500, 99), 1800)
	t.eq(R.Prize("Eletronicos", 8000, 3), 9920)
	t.eq(R.Prize("Joalheria", 40000, 4), 51200)
	t.eq(R.Prize("Joalheria", LootRules.Value(40000, "Epico"), 4), 204800)
	t.eq(R.Prize("Pastelaria", 60, 4), 60)
	t.eq(R.Percent("Posto", 2), 20)
	t.eq(R.Percent("Eletronicos", 3), 24)
	t.eq(R.Percent("Joalheria", 4), 28)
	t.eq(R.Percent("Pastelaria", 4), 0)

	-- por minuto: a viagem inteira (andar, segurar, voltar com o malote) sem e com o desafio. `Person` = quanto a pessoa demora: esperar a
	-- faixa e reagir, repetir uma luz, ligar um fio (s). O dono quer no máximo 15% a mais nas zonas 3 a 5, para o rápido e para o devagar
	local people = { rapido = { Dial = 0.55, Lights = 0.35, Wires = 0.6 }, comum = { Dial = 1, Lights = 0.6, Wires = 1.1 } }
	local function hackTime(id, person)
		local def = H.Shops[id]
		local total = 0
		for level = 1, def.Pistons do
			local round = R.New(def.Game, level, Rng.new(level), 0)
			total += R.ShownAt(round) + round.Total * person[def.Game] + (if level < def.Pistons then H.Pause else 0)
		end
		return total
	end
	local walk = Config.Player.WalkSpeed
	-- a velocidade com que cada zona fica possível (docs da polícia): do começo da zona até a esteira cheia
	for id, speeds in { Posto = { 16, 20, 32 }, Eletronicos = { 20, 23, 32 }, Joalheria = { 23, 25.4, 32 } } do
		local def = Config.Shops[id]
		local x = Config.Map.AvenueStartX + def.Start
		for _, speed in speeds do
			t.check(speed >= walk)
			local trip = x / speed + def.Hold + x / (speed * Config.Carry.SpeedMult)
			for name, person in people do
				local hack = hackTime(id, person)
				local before = def.Money / math.max(trip, def.Hold + def.Reopen)
				local after = R.Prize(id, def.Money, 99) / math.max(trip + hack, def.Hold + def.Reopen + hack)
				local gain = after / before - 1
				t.check(gain > 0, string.format("%s, %s a %.0f: o trabalho não compensa (%.1f%%)", id, name, speed, gain * 100))
				t.check(gain <= 0.15, string.format("%s, %s a %.0f: passou do teto (%.1f%%)", id, name, speed, gain * 100))
			end
		end
		t.check(hackTime(id, people.comum) <= def.Hold + 16, id .. ": o desafio inteiro é curto")
	end

	-- os textos, nas duas línguas
	for _, lang in { "pt", "en" } do
		local text = Strings[lang]
		for _, key in { "PROMPT_HACK", "HACK_DIAL", "HACK_LIGHTS_SHOW", "HACK_LIGHTS", "HACK_WIRES", "HACK_WRONG", "HACK_LATE", "HACK_OPEN", "HACK_PRIZE", "LOCK_BUSY", "LOCK_OPEN", "LOCK_WARN", "ROUTE_LOCKED" } do
			t.check(type(text[key]) == "string" and #text[key] > 0, lang .. ": falta " .. key)
		end
		for id in H.Shops do
			t.check(type(text["LOCK_" .. id]) == "string", lang .. ": a placa de " .. id)
		end
	end
end
