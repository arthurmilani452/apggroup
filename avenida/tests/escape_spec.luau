--[[
	escape_spec: as regras puras da fuga (Shared/EscapeRules; plano 2026-12-22-avenida-fuga, Tasks 1, 4 e 5).
	  - Config.Escape com os números do plano;
	  - sumido e rastro frio depois da fumaça e do esconderijo, e o raio de escolha de cada estado;
	  - quem pode usar, esconder e largar banana, com a chave do motivo;
	  - o bônus do skate e o "escapou";
	  - a saída do bueiro.
]]
return function(t)
	local R = t.require("ReplicatedStorage/Shared/EscapeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local E = Config.Escape

	-- números
	t.eq(E.Smoke.Price, 2500, "preço da fumaça"); t.eq(E.Smoke.Max, 3, "fumaça: no máximo 3")
	t.eq(E.Banana.Price, 800, "preço da banana"); t.eq(E.Banana.Max, 3, "banana: no máximo 3")
	t.eq(E.Skate.Price, 60000, "preço do skate"); t.eq(E.Skate.Bonus, 9, "bônus do skate")
	t.eq(E.Skate.Bonus / Config.Treadmill.Per, 15, "o skate vale 15 níveis da esteira, como sempre valeu")

	-- estado
	t.eq(R.State({}, 100), nil, "sem nada: sem estado")
	t.eq(R.State({ VanishUntil = 105, ColdUntil = 115 }, 104.9), "vanished", "antes do fim: sumido")
	t.eq(R.State({ VanishUntil = 105, ColdUntil = 115 }, 105), "cold", "no fim do sumiço começa o rastro frio")
	t.eq(R.State({ VanishUntil = 105, ColdUntil = 115 }, 114.9), "cold", "rastro frio")
	t.eq(R.State({ VanishUntil = 105, ColdUntil = 115 }, 115), nil, "acabou o rastro frio")
	t.eq(R.PickRadius("vanished"), 0, "sumido: ninguém escolhe")
	t.eq(R.PickRadius("cold"), 22.5, "rastro frio: só de perto")
	t.eq(R.PickRadius(nil), Config.Police.ChaseRadius, "normal: o raio da polícia")

	-- fumaça: 6 de nuvem + 4 sumido, e mais 10 de rastro frio; esconderijo: 1,5 de folga e 10 de rastro frio
	local v, c = R.AfterSmoke(100)
	t.eq(v, 110, "fumaça: sumido por 10 s"); t.eq(c, 120, "fumaça: frio até os 20 s")
	v, c = R.AfterHide(100)
	t.eq(v, 101.5, "sair do esconderijo: 1,5 s de folga"); t.eq(c, 111.5, "e 10 s de rastro frio")
	-- um uso mais curto nunca encurta o que já estava valendo
	local s = R.Extend({ VanishUntil = 110, ColdUntil = 120 }, 101.5, 111.5)
	t.eq(s.VanishUntil, 110, "o sumiço maior fica"); t.eq(s.ColdUntil, 120, "o rastro frio maior fica")

	-- usar
	local function no(ok, key, want, msg)
		t.eq(ok, false, msg); t.eq(key, want, msg .. " (motivo)")
	end
	t.eq((R.CanUse("Smoke", 1, false, false)), true, "com uma fumaça, usa")
	local ok, key = R.CanUse("Smoke", 0, false, false); no(ok, key, "ESCAPE_NONE", "sem fumaça não usa")
	ok, key = R.CanUse("Banana", 2, true, false); no(ok, key, "ESCAPE_KNOCKED", "nocauteado não usa")
	ok, key = R.CanUse("Smoke", 2, false, true); no(ok, key, "ESCAPE_HIDDEN", "escondido não usa")

	-- esconder
	local free = { Knocked = false, Hidden = false, Occupied = false }
	t.eq((R.CanHide(free, 50)), true, "esconderijo livre")
	local function hide(over)
		local p = table.clone(free)
		for k, val in over do p[k] = val end
		return R.CanHide(p, 50)
	end
	ok, key = hide({ Knocked = true }); no(ok, key, "HIDE_KNOCKED", "nocauteado não entra")
	ok, key = hide({ Hidden = true }); no(ok, key, "HIDE_ALREADY", "já escondido")
	ok, key = hide({ CooldownUntil = 60 }); no(ok, key, "HIDE_WAIT", "na espera")
	t.eq((hide({ CooldownUntil = 50 })), true, "a espera acabou")
	ok, key = hide({ SeenDist = 12 }); no(ok, key, "HIDE_SEEN", "policial a 12 studs vê")
	t.eq((hide({ SeenDist = 12.1 })), true, "a 12,1 não vê")
	ok, key = hide({ Occupied = true }); no(ok, key, "HIDE_BUSY", "tem alguém")

	-- banana
	t.eq((R.CanBanana(0, false)), true, "primeira casca"); t.eq((R.CanBanana(1, false)), true, "segunda casca")
	ok, key = R.CanBanana(2, false); no(ok, key, "BANANA_LIMIT", "a terceira no chão")
	ok, key = R.CanBanana(0, true); no(ok, key, "BANANA_NOT_HERE", "na praça ou numa base")

	-- skate
	t.eq(R.SkateBonus(true, nil, false, 10), 9, "de skate: +9")
	t.eq(R.SkateBonus(false, nil, false, 10), 0, "desligado: 0")
	t.eq(R.SkateBonus(true, nil, true, 10), 0, "dentro da base: 0")
	t.eq(R.SkateBonus(true, 13, false, 12.9), 0, "caído: 0"); t.eq(R.SkateBonus(true, 13, false, 13), 9, "levantou: +9")
	-- a conta de referência da spec: de skate e sem treino, foge da zona 2 e não da 3
	local carry = Config.Carry.SpeedMult * (Config.Treadmill.Base + E.Skate.Bonus)
	t.check(carry > Config.Police.Speed[2] and carry < Config.Police.Speed[3], "skate foge da zona 2, não da 3")

	-- escapou: 15 s desde o uso sem ninguém perseguir depois dele
	t.eq(R.Escaped(100, nil, 114.9), false, "14,9 s ainda não"); t.eq(R.Escaped(100, nil, 115), true, "15 s: escapou")
	t.eq(R.Escaped(100, 99, 115), true, "a perseguição de antes do uso não conta")
	t.eq(R.Escaped(100, 103, 115), false, "alguém perseguiu depois do uso")

	-- bueiro: a saída mais longe à frente; sem nenhuma à frente, a mais longe; menos de 2 bueiros, nenhuma
	local a, b, d, e = { X = 0, Z = 0 }, { X = 40, Z = 0 }, { X = 90, Z = 10 }, { X = -150, Z = 0 }
	t.eq(R.SewerExit(1, { a, b, d, e }, { X = 1, Z = 0 }), 3, "olhando para +X: o de 90")
	t.eq(R.SewerExit(1, { a, b, d, e }, { X = -1, Z = 0 }), 4, "olhando para -X: o de -150")
	t.eq(R.SewerExit(4, { a, b, d, e }, { X = -1, Z = 0 }), 3, "nenhum à frente: o mais longe")
	t.eq(R.SewerExit(1, { a }, { X = 1, Z = 0 }), nil, "um bueiro só não é túnel")
	t.eq(R.SewerExit(1, { a, b, d }, { X = 0, Z = 0 }), 3, "sem direção: o mais longe")
end
