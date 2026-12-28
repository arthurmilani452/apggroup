-- As novidades na linha do PRÓXIMO PRÊMIO (Shared/NextMore): a senha do dia e a obra do túnel. O que falta é o de verdade
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local CodeRules = t.require("ReplicatedStorage/Shared/CodeRules")
	local More = t.require("ReplicatedStorage/Shared/NextMore")
	local Rules = t.require("ReplicatedStorage/Shared/NextRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local T = Config.Tunnel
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
	-- O próximo tesouro, até o mostruário da frente da base encher
	---------------------------------------------------------------------
	t.check(More.Treasure(snap(), PACE) == nil, "sem o State dele, nada")
	local goal = { Item = "PastelGigante", ShopId = "Pastelaria", Rarity = "Raro", Zone = 1, Rate = 2 }
	one = More.Treasure(snap({ Treasures = { Text = "Coxinha=1", Slots = 3, Income = 1, Next = goal } }), PACE)
	t.check(one.Id == "Treasure1PastelGigante" and one.Have .. "/" .. one.Need == "1/3" and one.Money == 2 and one.What[1] == "ITEM_PastelGigante", "qual é e quanto rende")
	t.check(one.Seconds == PACE.Trip and one.Go == "Pastelaria" and one.Tap and not one.Ready, "uma viagem, e o toque leva até a loja")
	t.check(More.Treasure(snap({ Treasures = { Text = "Coxinha=1,Coxinha=1,Coxinha=1", Slots = 3, Next = goal } }), PACE) == nil, "cheio: não é mais meta")
	t.check(More.Treasure(snap({ Treasures = { Text = "", Slots = 3 } }), PACE) == nil, "nada ao alcance")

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
				string.gsub(list.NEXT_CODE, "{money}", "$999.999"),
				string.gsub(list.NEXT_TUNNEL, "{time}", clocks[1]), string.gsub(string.gsub(list.NEXT_MONEY, "{money}", "$999.999"), "{name}", list.NEXT_TUNNEL_NAME .. " 6"),
				string.gsub(list.NEXT_DONE, "{name}", list.NEXT_TUNNEL_NAME .. " 6"),
			} :: { any } do
				if type(text) == "string" then
					t.check(utf8.len(text) :: number <= Config.NextPrize.Letters, ("%s: %q passa de %d letras"):format(lang, text, Config.NextPrize.Letters))
				end
			end
		end
	end
	for _, icon in { "SenhaDoDia", "tunel" } do
		t.check(AssetIds[icon] ~= nil, icon .. " não está na lista de desenhos")
	end
	-- na fila com os outros, o mais perto ganha
	local dig: any = More.Tunnel(snap({ Tunnel = { Level = 1, Digging = NOW + 600 } }), PACE, NOW)
	local pick = Rules.Pick({ dig, More.Code(snap({ Code = code() }), PACE) :: any }, {}, 100, nil)
	t.eq(pick and pick.Id, "Code9", "a senha do dia sai antes da obra")
end
