-- O boneco vivo (Shared/LiveRules), a comemoração (Shared/CheerRules) e os textos do nome das zonas.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/LiveRules")
	local Cheer = t.require("ReplicatedStorage/Shared/CheerRules")
	local B = t.require("ReplicatedStorage/Shared/BodyClips")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local L = Config.LiveBody
	local function see(over)
		local s = { free = true, moving = false, air = false, fell = false, shop = false, armed = false, breath = 1 }
		for k, v in over or {} do
			s[k] = v
		end
		return s
	end

	-- parado: espera After, faz uma mania de cada vez, descansa Gap entre elas e nunca repete a mesma em seguida
	local one, now = R.New(0), 0
	local log, idle, last = {}, 0, nil
	while now < 240 do
		local act = R.Decide(one, see(), now, L, (now * 0.618) % 1)
		if act ~= last then
			if act then
				t.check(now >= L.After - 1e-6 and L.Acts[act] ~= nil, "mania cedo demais: " .. act)
				t.check(#log == 0 or (log[#log].name ~= act and now - log[#log].stop >= L.Gap[1] - 0.11), "a mesma mania em seguida, ou sem descanso")
				table.insert(log, { name = act, start = now, stop = now })
			end
			last = act
		end
		if act then
			log[#log].stop = now
			idle += L.Tick
		end
		now += L.Tick
	end
	local kinds = {}
	for i, row in log do
		kinds[row.name] = true
		t.check(i == #log or math.abs(row.stop - row.start - L.Acts[row.name]) < 0.25, row.name .. ": durou outra coisa")
	end
	t.check(kinds.CountCash and kinds.CoinFlip and kinds.LookAround, "alguma mania nunca aparece")
	t.check(idle / 240 < 0.4, "o boneco parado não para quieto")
	for name, seconds in L.Acts do
		t.check(B.Get(name) ~= nil and (B.Get(name).Looped or math.abs(B.Get(name).Length - seconds) < 1e-6), name .. ": o tempo não é o do clipe")
	end

	-- andar, bater, pegar o malote: para no mesmo passo e a espera recomeça
	one = R.New(0)
	t.eq(R.Decide(one, see(), 8, L, 0), "CountCash", "parado 8 s")
	t.eq(R.Decide(one, see({ moving = true }), 8.1, L, 0), nil, "andou e continuou contando")
	t.eq(R.Decide(one, see(), 14, L, 0), nil, "a espera não recomeçou")
	t.check(R.Decide(one, see(), 15.2, L, 0) ~= nil, "não voltou")
	t.eq(R.Decide(one, see({ free = false }), 15.3, L, 0), nil, "ocupado e continuou")
	-- a loja: ponta dos pés andando, e parado só vigia; com arma na mão também
	one = R.New(0)
	t.eq(R.Decide(one, see({ shop = true, moving = true }), 1, L, 0), "TipToe", "ponta dos pés")
	t.eq(R.Decide(one, see({ shop = true, moving = true, air = true }), 1.1, L, 0), nil, "ponta dos pés no ar")
	t.eq(R.Decide(one, see({ moving = true }), 1.2, L, 0), nil, "ponta dos pés na rua")
	t.eq(R.Decide(one, see({ shop = true }), 1.3 + L.ShopAfter, L, 0), "LookAround", "dentro da loja ele vigia")
	one = R.New(0)
	t.eq(R.Decide(one, see({ armed = true }), 8, L, 0), "LookAround", "contou dinheiro com o taco na mão")
	-- sem fôlego: entra em Low e só sai em High
	one = R.New(0)
	t.eq(R.Decide(one, see({ breath = 0.2 }), 1, L, 0), "Winded", "sem fôlego")
	t.eq(R.Decide(one, see({ breath = 0.45 }), 2, L, 0), "Winded", "levantou antes da hora")
	t.eq(R.Decide(one, see({ breath = 0.6 }), 3, L, 0), nil, "não levantou")
	t.eq(R.Decide(one, see({ breath = 0.45 }), 4, L, 0), nil, "abaixou de novo com fôlego")
	t.eq(R.Decide(one, see({ breath = 0.1, moving = true }), 5, L, 0), nil, "sem fôlego e andando: anda")

	-- a queda: só de Fall para cima, e no passo em que bate no chão
	local function drop(high, rate, bounce)
		local m, y, v, rolls, dt = R.New(0), high, 0, 0, 1 / rate
		for _ = 1, math.ceil(6 * rate) do
			v -= 196.2 * dt
			y += v * dt
			if y <= 0 then
				y = 0
				v = if bounce then 108 else 0
			end
			if R.Fall(m, y, dt, L) then
				rolls += 1
			end
		end
		return rolls
	end
	for _, rate in { 60, 30, 20, 144 } do
		t.eq(drop(30, rate), 1, "caiu 30 e não rolou uma vez")
		t.eq(drop(60, rate), 1, "caiu 60 e não rolou uma vez")
		t.eq(drop(8, rate), 0, "um pulo comum virou cambalhota")
		t.eq(drop(16, rate), 0, "descer do telhado baixo virou cambalhota")
		t.eq(drop(30, rate, true), 0, "rolando em cima do trampolim")
	end
	local m = R.New(0)
	R.Fall(m, 200, 0.1, L)
	t.check(not R.Fall(m, 3, 0.1, L) and not R.Fall(m, 3, 0.1, L), "teleporte virou queda")
	one = R.New(0)
	t.eq(R.Decide(one, see({ fell = true }), 1, L, 0), "RollLand", "caiu e não rolou")
	t.eq(R.Decide(one, see({ moving = true }), 1.4, L, 0), "RollLand", "a cambalhota parou no meio")
	t.eq(R.Decide(one, see(), 1.1 + L.Roll.Time, L, 0), nil, "a cambalhota não acabou")
	t.eq(L.Roll.Time, B.Get("RollLand").Length, "o tempo da cambalhota não é o do clipe")
	t.check(R.Speed(16, L.TipToe) > R.Speed(8, L.TipToe) and R.Speed(400, L.TipToe) <= L.TipToe.Fastest + L.TipToe.Step / 2, "o passo da ponta dos pés")

	-- a moeda sai da mão e volta para ela, sem pulo
	t.eq(R.Coin(0.2, L.Coin), nil, "moeda no ar cedo demais")
	t.eq(R.Coin(1.3, L.Coin), nil, "moeda no ar tarde demais")
	t.check(math.abs(R.Coin((L.Coin.Out + L.Coin.Back) / 2, L.Coin) - L.Coin.High) < 1e-6 and R.Coin(L.Coin.Out + 0.01, L.Coin) < 0.3, "o arco da moeda")

	-- a comemoração: sobe com o dinheiro e com a raridade, e nunca quebra com dado estranho
	local C = Config.Cheer
	t.eq(Cheer.Tier(35, nil, C), 1, "35")
	t.eq(Cheer.Tier(300, nil, C), 2, "300")
	t.eq(Cheer.Tier(8000, nil, C), 3, "8000")
	t.eq(Cheer.Tier(40000, nil, C), 4, "40000")
	t.eq(Cheer.Tier(30, "Lendario", C), 4, "lendário")
	t.eq(Cheer.Tier(40000, "Comum", C), 4, "item comum caro")
	for _, odd in { false, "x", 0 / 0, -5, {} } do
		t.eq(Cheer.Tier(odd, odd, C), 1, "valor estranho")
	end
	local before = -1
	for i, tier in C.Tiers do
		local clip = B.Get(tier.Clip)
		t.check(clip ~= nil and not clip.Looped and tier.From > before and tier.At < clip.Length, "festa " .. i)
		t.check(not tier.Stand or (C.Tiers[tier.Else] and not C.Tiers[tier.Else].Stand), "festa " .. i .. ": e se a pessoa não para?")
		before = tier.From
	end

	-- cada zona ligada tem nome, frase e cor, nas duas línguas; a frase cabe no papel
	local Z = Config.ZoneTitle
	for lang, texts in Strings do
		if type(texts) == "table" and texts.ZONE_1 then
			for zone = 1, Config.Map.ActiveZones do
				t.check(type(texts["ZONE_" .. zone]) == "string" and Z.Colors[zone] ~= nil, lang .. ": zona " .. zone)
				local joke = texts["ZONE_JOKE_" .. zone]
				t.check(type(joke) == "string" and utf8.len(joke) <= 52, lang .. ": frase da zona " .. zone)
			end
			t.check(string.find(texts.ZONE_TIP, "{weapon}", 1, true) ~= nil, lang .. ": ZONE_TIP")
		end
	end
	t.check(Z.In + Z.Hold + Z.Out < 2.2, "o nome da zona fica tempo demais")
end
