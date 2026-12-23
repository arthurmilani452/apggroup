-- Natal na tela (Frente C): as contas do Shared/NatalScreenRules (o pisca das luzes, a placa do Ladrão Noel, o que veio no presente,
-- a hora de abrir o cartão e de avisar, o gorro) e a neve do evento no Shared/WeatherRules. O Config.Natal é escrito por outra
-- frente: aqui entram os números do plano.
return function(t)
	local N = t.require("ReplicatedStorage/Shared/NatalScreenRules")
	local W = t.require("ReplicatedStorage/Shared/WeatherRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	-- as luzes: o grupo pelo nome da peça (o do modelo do Blender)
	t.eq(N.Group("Luz1_FFC83D_Neon"), 1, "Luz1")
	t.eq(N.Group("Luz2_FF3455_Neon"), 2, "Luz2")
	t.eq(N.Group("Luz3_35D97C_Neon"), 3, "Luz3")
	for _, name in { "Luz_FFFFFF_Neon", "Luz4_FFFFFF_Neon", "Luz12_FFFFFF_Neon", "Folha_2E8B57", "xLuz1_FFFFFF", "" } do
		t.eq(N.Group(name), nil, name .. " não é lâmpada")
	end
	-- um grupo aceso por vez, trocando a cada Step (0,6 s), na ordem 1, 2, 3; com menos movimento, todos acesos
	t.eq(N.Step, 0.6, "o passo do pisca")
	local seen = {}
	for k = 0, 5 do
		table.insert(seen, N.Lit(100 * 3 * N.Step + (k + 0.5) * N.Step, false))
	end
	t.eq(table.concat(seen, ","), "1,2,3,1,2,3", "a roda das luzes")
	t.eq(N.Lit(12.3, true), 0, "menos movimento: todas acesas, paradas")
	t.check(N.Bright(0, 1) and N.Bright(0, 3), "0 = todas acesas")
	t.check(N.Bright(2, 2) and not N.Bright(2, 1) and not N.Bright(2, 3), "só o grupo da vez")
	t.eq(N.LightRange, 220, "longe disso as luzes não gastam nada")
	t.eq(N.MusicRange, 70, "a caixinha some a 70 studs")

	-- a placa do Ladrão Noel
	local now = 1798100000
	local over = 1799290800 -- Config.Natal.Until do plano
	local function sign(natal: any, at: number?): string
		local kind, left = N.Sign(natal, at or now, over)
		return tostring(kind) .. (if left then ":" .. left else "")
	end
	t.eq(sign(nil), "nil", "sem State, sem placa")
	t.eq(sign({ Count = 0, Ready = true }), "ready", "tem presente")
	t.eq(sign({ Count = 1, Ready = false, NextAt = now + 90 }), "wait:90", "já pegou: o tempo que falta")
	t.eq(sign({ Count = 1, Ready = false, NextAt = now + 90 }, now + 90), "ready", "virou o dia com o jogador na praça")
	t.eq(sign({ Count = 9, Ready = false }), "last", "o último presente já foi")
	t.eq(sign({ Count = 9, Ready = false, NextAt = over }), "last", "amanhã o Natal já acabou")
	t.eq(sign({ Count = 9, Ready = true }, over + 1), "nil", "o evento acabou com o servidor ligado")
	-- o tempo que falta: horas e minutos; na última hora, minutos e segundos
	t.eq(N.Left(5 * 3600 + 12 * 60 + 40), "5h 12min", "horas")
	t.eq(N.Left(3600), "1h 00min", "uma hora")
	t.eq(N.Left(3599.2), "1h 00min", "arredonda para cima, como as outras contagens")
	t.eq(N.Left(3599), "59:59", "a última hora")
	t.eq(N.Left(61), "1:01", "minutos e segundos")
	t.eq(N.Left(-3), "0:00", "nunca negativo")

	-- o que veio: na ordem do servidor, com o ícone; o que a tela não conhece (ou sem quantidade) fica de fora
	local items = N.Items({
		{ kind = "Money", amount = 12500 },
		{ kind = "Smoke", amount = 1 },
		{ kind = "Banana", amount = 1 },
		{ kind = "Decoder", amount = 1, id = "Raro" },
		{ kind = "Parts", amount = 10 },
		{ kind = "Foguete", amount = 1 },
		{ kind = "Decoder", amount = 1, id = "Nenhum" },
		{ kind = "Smoke", amount = 0 },
		"lixo",
	} :: any)
	local got = {}
	for _, item in items do
		table.insert(got, item.Kind .. "=" .. item.Icon .. "x" .. item.Amount)
	end
	t.eq(table.concat(got, " "), "Money=malotex12500 Smoke=fumacax1 Banana=casca_bananax1 Decoder=decod_rarox1 Parts=pecasx10", "os prêmios")
	t.eq(#N.Items(nil), 0, "sem lista, nada")
	t.eq(#N.Items("x"), 0, "lista errada, nada")
	local ids = t.require("ReplicatedStorage/Shared/AssetIds")
	for _, item in items do
		t.check(ids[item.Icon] ~= nil, "o ícone " .. item.Icon .. " existe no AssetIds")
	end

	-- o cartão espera a vez: nada na frente, ninguém atrás, nada na mão
	local free = {}
	t.check(N.Free(free), "nada acontecendo: abre")
	for _, key in { "Title", "Cinema", "Comic", "Museum", "Tutorial", "Chased", "Knocked", "Alarm", "Carrying", "Hidden", "Holding", "Dead" } do
		t.check(not N.Free({ [key] = true }), "não abre com " .. key)
		t.check(table.find(N.Blocks, key) ~= nil, key .. " está na lista")
	end
	t.eq(#N.Blocks, 12, "os doze motivos de esperar")

	-- o aviso: uma vez por entrada, livre, com presente esperando e sem painel aberto
	t.check(N.Call(false, true, true, false), "avisa")
	t.check(not N.Call(true, true, true, false), "só uma vez")
	t.check(not N.Call(false, false, true, false), "espera o título, o tutorial e o golpe")
	t.check(not N.Call(false, true, false, false), "sem presente, sem aviso")
	t.check(not N.Call(false, true, true, true), "com um painel aberto, espera")

	-- o gorro de cada bichinho: a barra em volta da cabeça, sem passar da largura dela
	for _, kind in { "Pombo", "Caranguejo", "Cachorro", "Gato" } do
		local hat = N.Hats[kind]
		t.check(hat ~= nil, kind .. " tem gorro")
		if hat then
			t.check(hat.Scale > 0.3 and hat.Scale <= 1, kind .. ": o tamanho do gorro")
			t.eq(hat.At[1], 0, kind .. ": no meio da cabeça")
			t.check(hat.Tilt >= 0 and hat.Tilt <= 25, kind .. ": caído para trás, longe dos olhos")
		end
	end

	-- a neve do evento -------------------------------------------------------------------------------------------------
	local byName = {}
	for n, zone in Config.Zones do
		byName[zone.Name] = n
	end
	local base = table.clone(Config)
	base.Natal = nil
	t.eq(W.Event(base, true), nil, "sem o Config.Natal não há neve do evento")
	base.Natal = { Weather = { Kind = "Neve", Rate = 45 } }
	t.eq(W.Event(base, false), nil, "evento desligado: o clima de sempre")
	local snow = W.Event(base, true)
	t.check(snow ~= nil and snow.Rate == 45 and snow.Kind == "Neve", "a taxa do Config.Natal")
	t.check(W.Event(base, true) == snow, "a mesma tabela sempre: o emissor não é refeito ao trocar de zona")
	-- o que o Config.Natal não disser vem da neve da Montanha Nevada (nenhum campo pode faltar para o emissor)
	local hill = Config.Weather.Zones["Montanha Nevada"]
	for key in hill do
		t.check(snow[key] ~= nil, "a neve do evento tem " .. key)
	end
	t.eq(snow.Drop, hill.Drop, "a altura vem da Montanha")
	for n, zone in Config.Zones do
		local fx = W.For(base, n, snow)
		if zone.Name == "Vulcao" then
			t.eq(fx, Config.Weather.Zones.Vulcao, "o Vulcão fica com as cinzas dele")
		elseif zone.Name == "Montanha Nevada" then
			t.eq(fx, hill, "a Montanha fica com a neve dela")
		else
			t.eq(fx, snow, zone.Name .. ": neva (no lugar das folhas e da poeira)")
		end
		t.eq(W.For(base, n), Config.Weather.Zones[zone.Name], zone.Name .. ": sem evento, nada muda")
	end
	t.eq(W.For(base, 0, snow), snow, "neva na praça")
	t.eq(W.For(base, 0), nil, "sem evento a praça fica sem clima")
	t.eq(W.For(base, 99, snow), nil, "zona que não existe")
	t.eq(W.For(base, -1, snow), nil, "ainda sem zona")
	t.eq(W.Rate(base, snow, true), 45 * Config.Weather.LowGfx, "gráficos baixos: metade da neve")
	-- na divisa das duas neves os flocos que já caem ficam; outra coisa (folha, cinza) some com a zona dela
	t.check(not W.Wipe("Neve", hill), "da neve do evento para a da Montanha: os flocos terminam de cair")
	t.check(W.Wipe("Folhas", snow) and W.Wipe("Neve", Config.Weather.Zones.Vulcao) and W.Wipe("Neve", nil), "o resto some na hora")
end
