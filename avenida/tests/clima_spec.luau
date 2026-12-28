-- O clima maluco (Shared/ClimaRules, Config.Clima): a hora, a fila sem repetir, a chuva de dinheiro e os ganchos nos outros módulos
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/ClimaRules")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Clima
	local M = C.Dinheiro
	local function part(_name: string, run: () -> ())
		run()
	end

	part("a cada 10 minutos, 2 minutos de clima, entre a corrida e o carro-forte", function()
		t.eq(C.Every, 600)
		t.eq(C.Long, 120)
		for n = 0, 3 do
			local start = 1.7e9 - 1.7e9 % 600 + n * 600 + C.Offset
			t.eq((R.At(start - 0.1)), nil)
			local kind, at = R.At(start)
			t.check(kind)
			t.eq(at, start)
			t.eq((R.At(start + C.Long - 0.1)), kind)
			t.eq((R.At(start + C.Long)), nil)
			-- o carro-forte sai em 150 (mod 600) e some até 350; o clima acaba antes do aviso do seguinte (a corrida, no meio, é com o race_spec)
			t.check(start % 600 - C.Counter >= 350 and (start + C.Long) % 600 <= Config.Armored.Offset - Config.Armored.Warn)
		end
	end)

	part("nunca dois iguais seguidos, nem na emenda da fila; os dois aparecem o mesmo tanto, e a neblina saiu", function()
		local seen = {}
		for slot = 0, #C.Order - 1 do
			local kind = R.Kind(slot)
			t.check(kind ~= R.Kind(slot + 1), kind .. " repetido na vez " .. slot)
			t.check(C[kind] and C[kind].Light, kind)
			seen[kind] = (seen[kind] or 0) + 1
		end
		t.eq(seen.Apagao, seen.Dinheiro)
		-- a neblina de pastel (a fumaça bege que cobria a rua) foi tirada a pedido do dono: nem na fila, nem nos números, nem nos textos
		t.eq(seen.Pastel, nil)
		t.eq(C.Pastel, nil)
		for kind, spec in C do
			local light = type(spec) == "table" and spec.Light
			t.check(not light or (light.Density == nil and light.Haze == nil and light.Air == nil), kind .. ": nenhum clima fecha a vista da rua")
		end
		for _, lang in { "pt", "en" } do
			t.eq(Strings[lang].CLIMA_SOON_Pastel, nil)
			t.eq(Strings[lang].CLIMA_ON_Pastel, nil)
		end
	end)

	part("o próximo é o que o At diz quando chega a hora dele, e o contador só aparece no último minuto", function()
		local now = 1.7e9 + 17
		for _ = 1, 12 do
			local start, kind = R.Next(now)
			t.check(start > now and start - now <= C.Every)
			t.eq((R.At(start + 1)), kind)
			t.eq(R.Eta(start - C.Counter - 1, start), nil)
			t.eq(R.Eta(start - 30, start), 30)
			t.eq(R.Eta(start, start), nil)
			now = start + 1
		end
		t.eq(R.Eta(now, nil), nil)
	end)

	part("a hora de chuvas paga o de sempre: duas viagens de roubo, seja qual for a fila", function()
		local rains = 0
		for slot = 0, #C.Order - 1 do
			rains += if R.Kind(slot) == "Dinheiro" then 1 else 0
		end
		local hour = 3600 / C.Every * rains / #C.Order
		t.eq(hour, 3, "chuvas por hora")
		-- quando a fila tinha a neblina eram duas por hora, valendo uma viagem cada (e no mínimo $60)
		t.check(math.abs(hour * M.Trips - 2) < 1e-6, "as chuvas da hora valem " .. hour * M.Trips .. " viagens")
		t.eq(hour * M.Least, 2 * 60, "e o mínimo da hora também não muda")
	end)

	part("a chuva inteira vale dois terços de uma viagem de roubo da zona da pessoa, contando a arma dela", function()
		local function total(weapons: any): number
			local prize, sum = R.Prize(weapons), 0
			t.eq(#prize, M.Waves * M.Notes)
			for _, value in prize do
				t.check(value >= 1 and value % 1 == 0, "dinheiro inteiro")
				sum += value
			end
			return sum
		end
		local top = 0
		for id in Config.Weapons do
			local best = 0
			for _, heist in HeistBook.List() do
				if not heist.Big and HeistBook.Ready(heist, { [id] = 1 }) then
					best = math.max(best, heist.Money)
				end
			end
			t.eq(total({ [id] = 1 }), math.max(M.Least, math.floor(best * M.Trips)), id)
			top = math.max(top, best)
		end
		t.eq(top, Config.Shops.Joalheria.Money, "com a melhor arma, a conta é a da Joalheria")
		t.eq(total({ Soco = 1 }), Config.Shops.Pastelaria.Money * 2 / 3, "no soco, a da Pastelaria")
		t.eq(total({}), total({ Soco = 1 }))
		t.eq(total(nil), total({}))
	end)

	part("as vezes da chuva cabem nos 2 minutos, cada nota sai uma vez só e nunca passa do que o NoteRain aceita", function()
		t.eq(R.Wave(0), 0)
		t.eq(R.Wave(M.First), 1)
		t.eq(R.Wave(M.First + M.Gap), 2)
		t.eq(R.Wave(C.Long), M.Waves)
		t.check(M.First + (M.Waves - 1) * M.Gap + M.Stay <= C.Long, "a última some depois do fim")
		t.check(M.Notes <= Config.NoteRain.Most)
		t.check(math.ceil(M.Stay / M.Gap) <= Config.NoteRain.Drops)
		local prize, sum, all = R.Prize({}), 0, 0
		for _, v in prize do
			all += v
		end
		for wave = 1, M.Waves do
			local share = R.Share(prize, wave)
			t.eq(#share, M.Notes)
			for _, v in share do
				sum += v
			end
		end
		t.eq(sum, all)
	end)

	part("as notas caem na avenida, perto da pessoa e longe umas das outras, em qualquer ponto dela", function()
		for x = -120, Config.Map.AvenueStartX + Config.Map.ZoneLength * Config.Map.ActiveZones + 155, 37 do
			for seed = 0, 200, 23 do
				local points = R.Spots(x, seed)
				t.eq(#points, M.Notes, "x " .. x)
				local near = math.clamp(x, M.Street.From, M.Street.To)
				for i, p in points do
					t.check(p.X >= M.Street.From and p.X <= M.Street.To and math.abs(p.Z) <= M.Street.Half, "fora da rua")
					t.check(math.abs(p.X - near) <= M.Outer * 1.5 + 0.1, "longe demais")
					for j = 1, i - 1 do
						t.check(math.sqrt((p.X - points[j].X) ^ 2 + (p.Z - points[j].Z) ^ 2) > 3, "uma em cima da outra")
					end
				end
			end
		end
	end)

	-- a altura dos arcos e a dos carros voadores saem do mapa: tests/test_clima.py
	part("o helicóptero passa por cima dos arcos, não dá salto e só para longe deles, na frente da pessoa", function()
		local K, Map = M.Chopper, Config.Map
		for zone = 0, Map.ActiveZones do
			local arch = Map.AvenueStartX + zone * Map.ZoneLength
			for dx = -K.Arch.Flat, K.Arch.Flat do
				t.eq(R.Height(arch + dx), K.Arch.High, "em cima do arco " .. arch)
			end
		end
		local clear = K.Arch.Flat + K.Arch.Ramp
		local last = Map.AvenueStartX + Map.ActiveZones * Map.ZoneLength -- o fim da avenida aberta
		local under = Map.AvenueStartX + (K.Under.Zone - 1) * Map.ZoneLength -- o começo da zona dos carros voadores
		for x = -60, last + 155 do
			t.check(math.abs(R.Height(x + 1) - R.Height(x)) <= 1.05, "degrau em " .. x)
			for _, now in { x - 200, x - 30, x, x + 30, x + 200 } do
				local at = R.Hover(x, now)
				for zone = 0, Map.ActiveZones do
					t.check(math.abs(at - Map.AvenueStartX - zone * Map.ZoneLength) >= clear, "parou perto do arco, com a pessoa em " .. x)
				end
				t.eq(R.Height(at), if at > under and at < under + Map.ZoneLength then K.Under.High else K.High, "altura parado")
				if x > Map.AvenueStartX and x < last - 145 then
					t.check(at - x >= -K.Ahead and at - x <= 2 * clear + K.Ahead / 2, "longe da pessoa em " .. x .. ": " .. at)
				end
			end
		end
		-- a pessoa parada na linha não faz ele ir e voltar: depois de pular o arco, um passo para trás não o traz de volta
		local line = Map.AvenueStartX + Map.ZoneLength - clear
		t.eq(R.Hover(line - 1, line), line, "antes")
		t.eq(R.Hover(line + 1, line), line + 2 * clear, "passou por ele: pula o arco")
		t.eq(R.Hover(line - 3, line + 2 * clear), line + 2 * clear, "um passo para trás")
		t.eq(R.Hover(line - 20, line + 2 * clear), line, "voltou de verdade")
	end)

	-- o aviso do topo tem 404 de largura: com mais de uns 36 sinais a letra fica menor que 22 e some no celular
	part("os avisos existem nas duas línguas e cabem no aviso do topo com letra que se lê no celular", function()
		for lang, texts in { pt = Strings.pt, en = Strings.en } do
			for _, kind in { "Apagao", "Dinheiro" } do
				for _, key in { "CLIMA_SOON_" .. kind, "CLIMA_ON_" .. kind } do
					t.check(type(texts[key]) == "string" and utf8.len(texts[key]) <= 36, lang .. " " .. key)
				end
			end
			t.check(texts.CLIMA_CLOCK and utf8.len(texts.CLIMA_OFF_Apagao) <= 36, lang)
		end
	end)
end
