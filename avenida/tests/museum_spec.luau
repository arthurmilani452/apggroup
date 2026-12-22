-- Museu do Sol (docs/superpowers/plans/2026-12-22-avenida-museu.md): as regras puras do desafio, os números, o prêmio e os textos
return function(t)
	local R = t.require("ReplicatedStorage/Shared/MuseumRules")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local Drops = t.require("ReplicatedStorage/Shared/Drops")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local H = Config.BigHeists.MuseuSol

	-- os números aprovados
	t.eq(H.Money, 1100)
	t.eq(H.Keys, 4)
	t.eq(H.Seconds, 16)
	t.eq(H.Zone, 3)
	t.check(H.Leave > H.PromptDistance, "quem começou na borda do prompt não pode já nascer longe demais")
	t.check(H.Reopen > Config.Shops.Posto.Reopen, "espera maior que a do Posto")
	t.check(Config.Shops.MuseuSol == nil, "o museu não é loja")

	-- sorteio: 4 símbolos de 1 a 4, nunca o mesmo duas vezes seguidas, todos saem
	local seen = {}
	for seed = 1, 400 do
		local s = R.New(Rng.new(seed), H.Keys, 100, H.Seconds)
		t.eq(#s.Keys, 4)
		t.eq(s.Step, 1)
		t.eq(s.Stop, 116)
		t.eq(s.Done, false)
		for i, key in s.Keys do
			t.check(key % 1 == 0 and key >= 1 and key <= R.SYMBOLS, "símbolo fora de 1 a 4")
			t.check(i == 1 or s.Keys[i - 1] ~= key, "o mesmo símbolo duas vezes seguidas")
			seen[i .. ":" .. key] = true
		end
	end
	for i = 1, 4 do
		for key = 1, R.SYMBOLS do
			t.check(seen[i .. ":" .. key], "nunca saiu o símbolo " .. key .. " no passo " .. i)
		end
	end

	local function session(): any
		return { Keys = { 2, 4, 1, 3 }, Step = 1, Stop = 116, Done = false }
	end

	-- o golpe inteiro
	local s = session()
	t.eq(R.Answer(s, 1, 2, 101), "next")
	t.eq(s.Step, 2)
	t.eq(R.Answer(s, 1, 2, 101.1), "stale", "toque duplo: o passo antigo não é erro")
	t.eq(s.Step, 2)
	t.eq(s.Done, false)
	t.eq(R.Answer(s, 2, 4, 102), "next")
	t.eq(R.Answer(s, 3, 1, 103), "next")
	t.eq(R.Answer(s, 4, 3, 115.99), "won")
	t.eq(s.Done, true)
	t.eq(R.Answer(s, 4, 3, 115.995), "stale", "depois de vencer nada mais conta")
	t.eq(R.Answer(s, 5, 1, 115.996), "stale")

	-- errar, demorar, lixo
	s = session()
	t.eq(R.Answer(s, 1, 3, 101), "wrong")
	t.eq(s.Done, true)
	t.eq(R.Answer(s, 1, 2, 101), "stale", "depois de errar não tem segunda chance")
	s = session()
	t.eq(R.Answer(s, 1, 2, 116), "late", "no limite exato já acabou")
	t.eq(s.Done, true)
	s = session()
	for _, bad in { { "1", 2 }, { 1, "2" }, { 1, 0 }, { 1, 5 }, { 1, 1.5 }, { 1, 0 / 0 }, { {}, {} }, { 1, math.huge }, { 0 / 0, 2 }, { 7, 2 } } do
		t.eq(R.Answer(s, bad[1], bad[2], 101), "bad")
		t.eq(s.Done, false, "lixo não derruba o golpe")
	end
	t.eq(R.Answer(s, nil, nil, 101), "bad")
	t.eq(R.Answer(s, 1, 2, 101), "next", "e o golpe segue")

	-- o que quebra o golpe sem resposta
	s = session()
	t.eq(R.Broken(s, 105, 4, 12, false), nil)
	t.eq(R.Broken(s, 105, 12, 12, false), nil, "na borda ainda vale")
	t.eq(R.Broken(s, 105, 12.01, 12, false), "away")
	t.eq(R.Broken(s, 105, nil, 12, false), "away", "sem personagem")
	t.eq(R.Broken(s, 116, 4, 12, false), "late")
	t.eq(R.Broken(s, 105, 4, 12, true), "knocked")
	t.eq(R.Broken(s, 116, 40, 12, true), "knocked", "o nocaute vem primeiro: não é culpa de quem caiu")

	-- só errar, demorar e se afastar tocam o alarme
	t.eq(R.Alarms("wrong"), true)
	t.eq(R.Alarms("late"), true)
	t.eq(R.Alarms("away"), true)
	for _, reason in { "won", "knocked", "left", "carrying" } do
		t.eq(R.Alarms(reason), false, reason)
	end

	-- o prêmio: pelo mesmo sorteio das lojas, melhor que o do Posto em planta e em peças
	local always = { Chance = function()
		return true
	end }
	local none = { Weapons = {}, Blueprints = {} }
	local mine, posto = Drops.Roll("MuseuSol", always, none), Drops.Roll("Posto", always, none)
	t.eq(mine.Blueprints.PeDeCabra, true)
	t.eq(mine.Decoders.Comum, 1)
	t.check(mine.Parts > posto.Parts, "mais peças que o Posto")
	t.eq(Drops.Roll("MuseuSol", always, { Weapons = { PeDeCabra = 0 }, Blueprints = {} }).Blueprints.PeDeCabra, nil, "quem já tem a arma não ganha a planta")
	t.eq(pcall(Drops.Roll, "NaoExiste", always, none), false)
	local function chance(list: any, kind: string): number
		for _, d in list do
			if d.Kind == kind then
				return d.Chance
			end
		end
		return 0
	end
	t.check(chance(H.Drops, "Blueprint") > chance(Config.Shops.Posto.Drops, "Blueprint"), "a planta cai mais aqui")

	-- textos nos dois idiomas
	for _, key in
		{ "SHOP_MuseuSol", "PROMPT_MUSEUM", "MUSEUM_TITLE", "MUSEUM_HINT", "MUSEUM_WRONG", "MUSEUM_LATE", "MUSEUM_AWAY", "MUSEUM_COMIC", "MUSEUM_SYMBOL_1", "MUSEUM_SYMBOL_2", "MUSEUM_SYMBOL_3", "MUSEUM_SYMBOL_4" }
	do
		t.check(type(Strings.pt[key]) == "string" and type(Strings.en[key]) == "string", key .. " em pt e en")
	end
end
