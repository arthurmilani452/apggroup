-- As novidades na linha do PRÓXIMO PRÊMIO (Shared/NextMore): o baú da quadrilha, a senha do dia e a obra do túnel. O que falta é o de verdade
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local CodeRules = t.require("ReplicatedStorage/Shared/CodeRules")
	local More = t.require("ReplicatedStorage/Shared/NextMore")
	local Rules = t.require("ReplicatedStorage/Shared/NextRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local G, T = Config.Gang, Config.Tunnel
	local PACE = { Trip = 90, Take = 1200, Rate = 20 }
	local NOW = 1800000000

	local function snap(over: any?)
		local s: any = { Wallet = 0, Vault = 0, Income = 10, House = 4, Weapons = { Soco = 1, Chinelo = 1 } } -- o Chinelo abre a praia: 2 pontos por roubo
		for k, v in over or {} do
			s[k] = v
		end
		return s
	end

	---------------------------------------------------------------------
	-- A quadrilha
	---------------------------------------------------------------------
	t.check(More.Gang(nil, snap(), PACE) == nil, "sem quadrilha, nada")
	t.check(More.Gang({ Need = 1, Left = 5 }, snap(), PACE) == nil, "ainda não montou")
	t.check(More.Gang({ Id = "a" }, snap(), PACE) == nil, "a ficha ainda não chegou")
	local one: any = More.Gang({ Id = "a", Points = 0, Mine = 0, Took = 0 }, snap(), PACE)
	t.eq(one.Key .. " " .. one.N .. " " .. one.Have .. "/" .. one.Need, "NEXT_GANGS 25 0/25", "faltam 25 para o primeiro baú")
	t.eq(one.Seconds, 13 * PACE.Trip, "13 roubos na praia, a 2 pontos cada")
	one = More.Gang({ Id = "a", Points = 24, Mine = 20, Took = 0 }, snap(), PACE)
	t.eq(one.Key .. " " .. one.N, "NEXT_GANG 1", "falta um só")
	t.eq(one.Seconds, PACE.Trip, "um roubo")
	one = More.Gang({ Id = "a", Points = 40, Mine = 2, Took = 0 }, snap(), PACE)
	t.eq(one.N .. " " .. one.Have .. "/" .. one.Need, (G.MinPoints - 2) .. " 2/" .. G.MinPoints, "o bando já chegou: falta a parte dela")
	one = More.Gang({ Id = "a", Points = 40, Mine = 12, Took = 1 }, snap(), PACE)
	t.eq(one.N .. " " .. one.Have .. "/" .. one.Need, "30 15/45", "do primeiro baú (25) ao segundo (70)")
	local last = G.Chest[#G.Chest].Points
	t.check(More.Gang({ Id = "a", Points = last, Mine = 12, Took = #G.Chest }, snap(), PACE) == nil, "abriu os cinco: acabou por esta semana")
	t.check(More.Gang({ Id = "a", Points = last, Mine = 1, Took = 0 }, snap(), PACE) ~= nil, "o bando abriu os cinco, mas ela ainda tem o que buscar")

	---------------------------------------------------------------------
	-- A senha do dia
	---------------------------------------------------------------------
	local function code(over: any?)
		local c: any = { Day = 9, Tries = {}, Won = false, Over = false, Total = 0 }
		for k, v in over or {} do
			c[k] = v
		end
		c.Next = CodeRules.Next(c.Total)
		return c
	end
	t.check(More.Code(snap(), PACE) == nil, "sem o State dela, nada")
	t.check(More.Code(snap({ Code = code({ Over = true, Won = true }) }), PACE) == nil, "já abriu hoje")
	t.check(More.Code(snap({ Code = code({ Wait = true }) }), PACE) == nil, "a senha ainda não chegou")
	one = More.Code(snap({ Code = code() }), PACE)
	t.eq(one.Key .. " " .. one.Have .. "/" .. one.Need, "NEXT_CODE 0/3", "nenhum cofre aberto: o primeiro marco é o terceiro")
	t.eq(one.Money, CodeRules.Money(Config.DailyCode.Minutes[1], 10, 2), "o que paga abrir na primeira")
	t.check(one.Seconds == Config.NextPrize.Code and not one.Ready, "leva um tempinho, e não é só pegar")
	one = More.Code(snap({ Code = code({ Tries = { {}, {}, {}, {} }, Total = 9 }) }), PACE)
	t.eq(one.Money, CodeRules.Money(Config.DailyCode.Minutes[5], 10, 2), "depois de quatro erradas, o prêmio é o da quinta")
	t.eq(one.Have .. "/" .. one.Need, "2/8", "de 7 a 15")
	one = More.Code(snap({ Code = code({ Total = 80 }) }), PACE)
	t.eq(one.Have .. "/" .. one.Need, "1/1", "passou de todos os marcos: a barra cheia, sem erro")

	---------------------------------------------------------------------
	-- O túnel
	---------------------------------------------------------------------
	t.check(More.Tunnel(snap(), PACE, NOW) == nil, "sem o State dele, nada")
	t.check(More.Tunnel(snap({ House = T.House - 1, Tunnel = { Level = 0, Digging = 0 } }), PACE, NOW) == nil, "casa pequena não tem alçapão")
	one = More.Tunnel(snap({ Tunnel = { Level = 0, Digging = 0 }, Wallet = 50000 }), PACE, NOW)
	t.eq(one.Id .. " " .. one.Key .. " " .. one.Money, "Dig1 NEXT_MONEY " .. (T.Stops[1].Price - 50000), "quanto falta para mandar cavar")
	one = More.Tunnel(snap({ Tunnel = { Level = 0, Digging = 0 }, Wallet = T.Stops[1].Price }), PACE, NOW)
	t.check(one.Ready and one.Go == "Hatch" and one.Key == "NEXT_DONE", "deu: a seta leva ao alçapão")
	one = More.Tunnel(snap({ Tunnel = { Level = 1, Digging = NOW + 600 } }), PACE, NOW)
	t.eq(one.Id .. " " .. one.Key .. " " .. one.Time, "Tunnel2 NEXT_TUNNEL 600", "a obra anda sozinha")
	t.eq(one.Have .. "/" .. one.Need, (T.Stops[2].Time - 600) .. "/" .. T.Stops[2].Time, "e a barra com ela")
	one = More.Tunnel(snap({ Tunnel = { Level = 1, Digging = NOW - 5 } }), PACE, NOW)
	t.check(one.Id == "Tunnel2" and one.Ready and one.Seconds == 0 and one.What[2] == 2, "a parada 2 está pronta")
	t.check(More.Tunnel(snap({ Tunnel = { Level = #T.Stops, Digging = 0 } }), PACE, NOW) == nil, "já vai a todas")

	---------------------------------------------------------------------
	-- Os textos cabem na linha, nas duas línguas, e os desenhos existem
	---------------------------------------------------------------------
	local clocks = { "9:59:59", "59:59" }
	for lang, list in Strings :: any do
		if type(list) == "table" and list.NEXT_CODE then
			for _, text in {
				string.gsub(list.NEXT_GANG, "{n}", "1"), string.gsub(list.NEXT_GANGS, "{n}", "170"), string.gsub(list.NEXT_CODE, "{money}", "$999.999"),
				string.gsub(list.NEXT_TUNNEL, "{time}", clocks[1]), string.gsub(string.gsub(list.NEXT_MONEY, "{money}", "$999.999"), "{name}", list.NEXT_TUNNEL_NAME .. " 6"),
				string.gsub(list.NEXT_DONE, "{name}", list.NEXT_TUNNEL_NAME .. " 6"),
			} :: { any } do
				if type(text) == "string" then
					t.check(utf8.len(text) :: number <= Config.NextPrize.Letters, ("%s: %q passa de %d letras"):format(lang, text, Config.NextPrize.Letters))
				end
			end
		end
	end
	for _, icon in { "BauQuadrilha", "SenhaDoDia", "tunel" } do
		t.check(AssetIds[icon] ~= nil, icon .. " não está na lista de desenhos")
	end
	-- na fila com os outros, o mais perto ganha
	local pick = Rules.Pick({ More.Code(snap({ Code = code() }), PACE) :: any, More.Gang({ Id = "a", Points = 0, Mine = 0, Took = 0 }, snap(), PACE) :: any }, {}, 100, nil)
	t.eq(pick and pick.Id, "Code9", "a senha do dia sai antes do baú")
end
