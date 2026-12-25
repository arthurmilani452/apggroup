-- o teto de velocidade dentro das lojas e da casa (Shared/IndoorRules; os números em Config.Indoors)
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local IR = t.require("ReplicatedStorage/Shared/IndoorRules")
	local TR = t.require("ReplicatedStorage/Shared/TreadmillRules")
	local PR = t.require("ReplicatedStorage/Shared/PoliceRules")
	local I, T = Config.Indoors, Config.Treadmill

	-- uma loja como as da avenida: a frente dela em z = 37 (o asfalto acaba em 24), a porta no meio
	local box = { X1 = 153, X2 = 237, Y1 = 0.2, Y2 = 18.2, Z1 = 37, Z2 = 105, DoorX = 195, DoorZ = 36 }
	local boxes = { box }
	local FAST = TR.Speed(T.MaxLevel)
	local function top(x, z, vx, vz, home, loaded, y)
		return IR.Top(boxes, home == true, loaded == true, x, y or 3, z, vx or 0, vz or 0)
	end

	t.eq(top(195, 60), I.Top, "no salão: o teto")
	t.eq(top(195, 60, 0, 0, false, true), I.Bag, "com o malote ou com alguém atrás: o outro")
	t.eq(top(195, 0), nil, "na rua, nenhum")
	t.eq(top(195, 60, 0, 0, false, false, 30), nil, "no telhado, nenhum")
	t.eq(top(195, 0, 0, 0, true), I.Top, "dentro da casa também")

	-- a freada começa antes da porta, só para quem vai entrar
	t.eq(top(195, 37 - FAST * I.Look + 0.5, 0, FAST), I.Top, "correndo para a porta: já freia na calçada")
	t.eq(top(195, 37 - FAST * I.Look - 0.5, 0, FAST), nil, "antes disso, não")
	t.eq(top(195, 30, 0, -FAST), nil, "saindo da loja, nunca")
	t.eq(top(100, 33, FAST, 0), nil, "correndo pela calçada, rente às lojas, nunca")
	t.eq(top(195 - I.Door - 6, 33, 0, FAST), nil, "de frente para a parede, longe da porta: não é entrar")
	t.eq(top(180, 26, 50, 50), I.Top, "na diagonal, mas pela porta: freia")
	for x = 90, 320, 5 do
		t.eq(top(x, 20, FAST, FAST * 0.2), nil, ("quem corre pela avenida, quase reto, não freia por causa da loja (x %d)"):format(x))
	end

	-- a conta
	t.eq(IR.Cap(72, nil), 72, "sem teto, a de sempre")
	t.eq(IR.Cap(72, I.Top), I.Top, "com teto, ele")
	t.eq(IR.Cap(24, I.Top), 24, "e quem anda mais devagar que o teto não muda")

	-- os números: o corpo tem de parar entre a porta e o balcão mais perto dela (13 studs, no Museu). O motor do Roblox freia perto de 140 studs/s²
	-- (conta nossa, não medida em aparelho); 0,2 s é o dedo saindo do direcional
	local BRAKE, HAND, NEAR = 140, 0.2, 13
	local function stop(v)
		return v * HAND + v * v / 2 / BRAKE
	end
	t.check(stop(I.Top) <= NEAR + 1, ("a %d, da ideia de parar até parar: %.1f studs"):format(I.Top, stop(I.Top)))
	t.check(stop(FAST) > 2 * NEAR, ("a %d seriam %.1f: por isso o teto"):format(FAST, stop(FAST)))
	-- chega na porta já no teto: Look dá tempo de o servidor ver (um Tick), a ordem chegar (0,08 s) e o corpo frear
	local far = FAST * (I.Tick / 2 + 0.08) + (FAST * FAST - I.Top * I.Top) / 2 / BRAKE
	t.check(FAST * I.Look >= far - 2, ("freia em %.1f studs; começa a %.1f da porta"):format(far, FAST * I.Look))
	-- e ninguém fica mais devagar que na versão 411, em que o nível 80 corria a 48, nem quem foge
	t.check(I.Bag >= 48 and I.Bag > PR.Speed(6), "fugindo lá dentro, corre mais que o policial mais rápido")
	t.check(I.Top < I.Bag and I.Top > T.Base * 1.5, "e o teto ainda é bem mais que a corrida do começo")
	for _, guard in Config.Guards do
		if type(guard) == "table" and type(guard.Speed) == "number" then
			t.check(I.Bag > guard.Speed and I.Top > guard.Speed, "mais que qualquer segurança de loja")
		end
	end
	-- quem está no nível da zona 6 com o malote não sente o teto
	t.check(TR.Speed(61) * Config.Carry.SpeedMult < I.Bag, "com o malote, só os níveis mais altos sentem")
end
