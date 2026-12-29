-- Os Tesouros (Shared/TreasureRules e TreasureBook): o que o roubo rende na frente da base
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TreasureRules")
	local Book = t.require("ReplicatedStorage/Shared/TreasureBook")
	local TrophyRules = t.require("ReplicatedStorage/Shared/TrophyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local function new(...): any
		local s = R.Clean(nil)
		for _, item in { ... } do
			table.insert(s.List, { Item = item, Finish = 1 })
		end
		return R.Clean(s)
	end
	local function names(s: any): string
		local out = {}
		for _, one in s.List do
			table.insert(out, one.Item)
		end
		return table.concat(out, " ")
	end

	---------------------------------------------------------------- quanto cada um rende
	do
		t.eq(R.Rate("Coxinha"), 1)
		t.eq(R.Rate("PastelGigante"), 2)
		t.eq(R.Rate("CaldoCana"), 3)
		t.eq(R.Rate("TachoOuro"), 5)
		t.eq(R.Rate("TachoOuro", 2), 8, "dourado: vez e meia")
		t.eq(R.Rate("TachoOuro", 3), 13, "arco-íris: duas vezes e meia")
		t.eq(R.Rate("Nada"), 0); t.eq(R.Rate(nil), 0); t.eq(R.Rate({}), 0)
		-- todo item de vitrine rende, mais raro rende mais, e mais longe também
		for _, trophy in TrophyRules.List do
			t.check(R.Rate(trophy.Item) > 0, trophy.Item .. " não rende nada")
		end
		for z = 1, 6 do
			local row = Book.Rates[z] :: any
			t.check(row.Comum < row.Raro and row.Raro < row.Epico and row.Epico < row.Lendario, "zona " .. z)
			if z > 1 then
				for rarity, rate in row do
					t.check(rate > (Book.Rates[z - 1] :: any)[rarity], rarity .. " da zona " .. z)
				end
			end
		end
		-- nunca passa da máquina: o mostruário cheio do melhor de tudo rende menos que o último nível dela
		t.check(6 * R.Rate("DiamanteGigante", 3) < Config.Farm.Income[10], "o arco-íris mais caro nos seis lugares")
	end

	---------------------------------------------------------------- o save
	do
		local s = R.Clean({ List = { { Item = "Coxinha", Finish = 9 }, { Item = "Xis", Finish = 1 }, 7, { Item = "TachoOuro", Finish = 2, Out = "sim" }, { Finish = 1 } }, Given = 1 })
		t.eq(names(s), "TachoOuro Coxinha", "só o que existe, do melhor para o pior")
		t.eq(s.List[2].Finish, 1); t.eq(s.List[1].Finish, 2); t.eq(s.List[1].Out, nil); t.eq(s.Given, false)
		t.eq(#R.Clean("lixo").List, 0); t.eq(#R.Clean({ List = 3 }).List, 0)
		t.eq(#new("Coxinha", "Coxinha", "Coxinha", "Coxinha", "Coxinha", "Coxinha", "Coxinha", "Coxinha").List, 6, "nunca passa dos seis")
	end

	---------------------------------------------------------------- pôr: lugar vago, depois só o que melhora
	do
		local s = new()
		local a = R.Put(s, 1, "Coxinha", 1)
		t.check(a ~= nil and a.Place == 1 and a.Rate == 1 and a.Gain == 1 and a.Out == nil, "o primeiro")
		R.Put(s, 1, "Coxinha", 1)
		t.eq(R.Income(s, 1), 2, "dois iguais valem")
		local b = R.Put(s, 1, "CaldoCana", 1)
		t.check(b.Place == 1 and b.Gain == 3, "o melhor vai para o meio")
		t.eq(R.Put(s, 1, "PastelQueijo", 1), nil, "cheio: igual ao pior não entra")
		local c = R.Put(s, 1, "PastelGigante", 1)
		t.check(c.Out == "Coxinha" and c.Gain == 1 and c.Place == 2, "troca pelo pior")
		t.eq(names(s), "CaldoCana PastelGigante Coxinha")
		t.eq(R.Income(s, 1), 6)
		t.eq(R.Put(s, 1, "Xis", 1), nil); t.eq(R.Put(s, 1, nil, 1), nil)
		-- a casa cresceu: mais um lugar
		t.check(R.Put(s, 2, "Coxinha", 1) ~= nil, "a casa 2 tem quatro lugares")
		t.eq(R.Income(s, 2), 7); t.eq(R.Income(s, 1), 6, "e na casa 1 só contam três")
		for house, n in { 3, 4, 5, 6 } do
			t.eq(R.Slots(house), n)
		end
		t.eq(R.Slots(99), 6); t.eq(R.Slots(nil), 3)
	end

	---------------------------------------------------------------- alguém está levando um: não rende, e não perde a vaga
	do
		local s = new("CaldoCana", "PastelGigante", "Coxinha")
		s.List[3].Out = true
		t.eq(R.Income(s, 1), 5)
		local got = R.Put(s, 1, "TachoOuro", 1)
		t.eq(got.Out, "PastelGigante", "sai o pior dos que estão no lugar")
		t.eq(names(s), "TachoOuro CaldoCana Coxinha")
		t.eq(R.Encode(s, 1), "TachoOuro=1,CaldoCana=1,Coxinha=1*")
		local back = R.Decode(R.Encode(s, 1))
		t.check(#back == 3 and back[3].Out and not back[1].Out and back[1].Rate == 5, "ida e volta")
		t.eq(#R.Decode(nil), 0); t.eq(#R.Decode(";;"), 0)
		-- entregou: sai o marcado, mesmo com outro igual
		local two = new("Coxinha", "Coxinha")
		two.List[2].Out = true
		t.check(R.Remove(two, "Coxinha", 1) and #two.List == 1 and two.List[1].Out == nil, "sai o que estava com o ladrão")
		t.eq(R.Remove(two, "Prancha", 1), false)
	end

	---------------------------------------------------------------- quem já jogava estreia com os da estante
	do
		local s = new()
		t.eq(R.Fill(s, 2, { Coxinha = 1, TachoOuro = 1, Prancha = 2, BoiaFlamingo = 1, CaldoCana = 1, Lixo = 1 }), 4)
		t.eq(names(s), "Prancha TachoOuro BoiaFlamingo CaldoCana", "os quatro melhores")
		t.eq(R.Fill(new(), 1, nil), 0)
	end

	---------------------------------------------------------------- o próximo a buscar
	do
		local g = R.Next(new("Coxinha"), 1, 1)
		t.check(g ~= nil and g.Zone == 1 and g.Rarity == "Comum" and g.Item ~= "Coxinha", "lugar vago: o mais fácil de pegar")
		g = R.Next(new("Coxinha", "PastelQueijo", "PaoFrances"), 1, 1)
		t.eq(g.Rarity, "Raro", "cheio de comuns: um raro")
		g = R.Next(new("Coxinha", "PastelQueijo", "PaoFrances"), 1, 2)
		t.check(g.Zone == 2 and g.Rarity == "Comum", "alcança a praia: o comum de lá já rende mais")
		g = R.Next(new("CaldoCana", "SonhoOuro", "OssoOuro"), 1, 1)
		t.eq(g.Item, "TachoOuro", "só falta o lendário")
		local full = new("DiamanteGigante", "DiamanteGigante", "DiamanteGigante")
		t.eq(R.Next(full, 1, 5), nil, "não há nada melhor ao alcance")
		t.check(R.Next(nil, nil, nil) ~= nil, "save novo: há um primeiro")
	end

	---------------------------------------------------------------- quem pode ser roubado
	do
		local function can(x: any): (boolean, string?)
			return R.CanSteal({ Save = x.Save or new("Coxinha", "CaldoCana"), House = 1, Shield = x.Shield or 0, Grown = x.Grown ~= false, Last = x.Last }, 1000)
		end
		t.eq(can({}), true)
		t.eq(select(2, can({ Shield = 5 })), "TREASURE_SHIELD")
		t.eq(select(2, can({ Grown = false })), "TREASURE_SHIELD", "ainda na lição")
		t.eq(select(2, can({ Save = new("Coxinha") })), "TREASURE_LAST", "o último ninguém tira")
		t.eq(select(2, can({ Last = 401 })), "TREASURE_REST")
		t.eq(can({ Last = 400 }), true, "passaram os dez minutos")
		local s = new("Coxinha", "CaldoCana", "TachoOuro")
		s.List[1].Out = true
		t.eq(select(2, can({ Save = s })), "TREASURE_BUSY", "um por vez")
		t.eq(can({ Save = new() }), false)
	end

	---------------------------------------------------------------- a disputa da praça: os três primeiros, o empate, e quem passou quem
	do
		local function base(id, text) return { Key = id, Id = id, Name = "P" .. id, Text = text } end
		local function show(rows) local out = {} for _, r in rows do table.insert(out, r.Name .. ":" .. r.Value .. ":" .. r.Place .. ":" .. tostring(r.Medal)) end return table.concat(out, " ") end
		t.eq(show(R.Rank({})), "", "ninguém")
		t.eq(show(R.Rank({ base(1, "Coxinha=1"), base(2, "") })), "P1:1:1:nil", "sozinho não há disputa, nem medalha")
		t.eq(show(R.Rank({ base(1, "Coxinha=1"), base(2, "TachoOuro=1") })), "P2:5:1:1 P1:1:2:nil", "o último não leva medalha")
		t.eq(show(R.Rank({ base(1, "Coxinha=1"), base(2, "Coxinha=1") })), "P1:1:1:nil P2:1:1:nil", "empate geral: ninguém")
		t.eq(show(R.Rank({ base(4, "Coxinha=1"), base(3, "CaldoCana=1"), base(2, "TachoOuro=1*"), base(1, "TachoOuro=2"), base(5, "TachoOuro=1") })),
			"P1:" .. R.Rate("TachoOuro", 2) .. ":1:1 P2:5:2:2 P5:5:2:2 P3:3:4:nil P4:1:5:nil", "empatados dividem o lugar, e o que estão levando ainda conta")
		local before = R.Rank({ base(1, "Coxinha=1"), base(2, "CaldoCana=1"), base(3, "TachoOuro=1") })
		local now = R.Rank({ base(1, "Coxinha=1,CaldoCana=1"), base(2, "CaldoCana=1"), base(3, "TachoOuro=1") })
		local moved = R.Moved(before, now, 1)
		t.check(moved ~= nil and moved.Up and moved.Who == "P2" and moved.Place == 2 and moved.Gap == 1, "passei a P2")
		moved = R.Moved(before, now, 2)
		t.check(moved ~= nil and not moved.Up and moved.Who == "P1" and moved.Place == 3 and moved.Gap == 1, "e ela soube quanto falta")
		t.check(R.Moved(before, now, 3) == nil and R.Moved(before, now, 9) == nil, "quem não mudou, ou não está, não ouve nada")
		t.check(R.Moved(before, R.Rank({ base(1, "Coxinha=1"), base(4, "TachoOuro=2"), base(3, "TachoOuro=1") }), 1) == nil, "quem entrou ou saiu não passou ninguém")
	end

	---------------------------------------------------------------- desligado, nada rende
	do
		Book.On = false
		t.eq(R.Income(new("TachoOuro"), 1), 0); t.eq((R.CanSteal({ Save = new("Coxinha", "CaldoCana"), House = 1, Grown = true }, 0)), false)
		Book.On = true
	end
end
