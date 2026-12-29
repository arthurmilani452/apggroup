-- A DISPUTA do servidor: o placar da máquina e da esteira, e quem está com o sapato de ouro (Shared/DisputeRules).
return function(t)
	local R = t.require("ReplicatedStorage/Shared/DisputeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LevelBook = t.require("ReplicatedStorage/Shared/LevelBook")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local function row(id, farm, level, over)
		local r = { Id = id, Name = "P" .. id, Plot = id, Farm = farm, Income = Formulas.FarmIncome(farm), Level = level }
		for k, v in over or {} do
			r[k] = v
		end
		return r
	end

	-- a máquina: em que lugar estou e quanto falta para passar o da frente ---------------------------------------------------------------
	local rows = { row(1, 4, 10), row(2, 6, 3), row(3, 5, 22), row(4, 1, 0) }
	local a = R.Rank(rows, "Farm", 1)
	t.eq(a.First.Id .. " " .. a.Place .. " " .. a.Of, "2 3 4", "o primeiro, o meu lugar e de quantos")
	t.eq(a.Ahead.Id .. " " .. a.Gap .. " " .. a.Need, "3 15 6", "na minha frente o P3: faltam 15 por segundo, e a máquina no nível 6 passa")
	a = R.Rank(rows, "Farm", 2)
	t.eq(a.Place .. " " .. tostring(a.Ahead) .. " " .. a.Gap .. " " .. tostring(a.Need), "1 nil 0 nil", "o primeiro não tem quem passar")
	t.eq(a.Next.Id .. " " .. a.Lead, "3 25", "e vê quem vem atrás")
	a = R.Rank(rows, "Farm", 99)
	t.eq(a.First.Id .. " " .. tostring(a.Place), "2 nil", "quem não está na lista só vê o primeiro")
	a = R.Rank({ row(1, 4, 0), row(2, 4, 0), row(3, 3, 0) }, "Farm", 2)
	t.eq(a.Place .. " " .. a.First.Id, "1 2", "empatado em primeiro: os dois estão em primeiro, e a pessoa se vê")
	t.eq(R.Rank({ row(1, 4, 0), row(2, 4, 0), row(3, 3, 0) }, "Farm", 3).Place, 3, "e o de baixo é o terceiro")
	a = R.Rank({ row(1, 9, 0), row(2, LevelBook.Open, 0) }, "Farm", 1)
	t.eq(tostring(a.Need) .. " " .. a.Gap, "nil " .. (Config.Farm.Income[LevelBook.Open] - Config.Farm.Income[9]), "o da frente já está no último nível: não há o que comprar para passar")
	t.eq(R.Rank({}, "Farm", 1).First, nil, "ninguém")

	-- a esteira: em km/h ---------------------------------------------------------------------------------------------------------------------
	a = R.Rank(rows, "Speed", 1)
	t.eq(a.First.Id .. " " .. a.Place .. " " .. a.Ahead.Id, "3 2 3", "a esteira tem a ordem dela")
	t.eq(a.Gap .. " " .. a.Need, "24 23", "12 níveis: 24 km/h; no nível 23 passa")
	t.eq(R.Value(row(9, 1, 0), "Speed") .. " " .. R.Value(row(9, 1, 80), "Speed") .. " " .. R.Value(row(9, 3, 0), "Farm"), "80 240 8", "os números que a tela já mostra")
	rows = { row(1, 4, 10), row(5, 9, nil, { Neighbor = true, Level = nil }) }
	rows[2].Level = nil
	a = R.Rank(rows, "Speed", 1)
	t.eq(a.Of .. " " .. a.First.Id, "1 1", "vizinho sem esteira contada fica fora da esteira")
	t.eq(R.Rank(rows, "Farm", 1).First.Id, 5, "mas concorre na máquina")
	a = R.Rank({ row(1, 1, 79), row(2, 1, 80) }, "Speed", 1)
	t.eq(tostring(a.Need), "nil", "o último nível da esteira")

	-- o sapato de ouro -----------------------------------------------------------------------------------------------------------------------------
	t.eq(R.Shoe({}, nil), nil, "ninguém")
	t.eq(R.Shoe({ row(1, 1, 0), row(2, 1, 0) }, nil), nil, "ninguém treinou ainda: não há sapato")
	t.eq(R.Shoe({ row(1, 1, 5), row(2, 1, 7) }, nil).Id, 2, "o mais rápido")
	t.eq(R.Shoe({ row(1, 1, 7), row(2, 1, 7) }, 2).Id, 2, "empatou: fica com quem já o tinha")
	t.eq(R.Shoe({ row(1, 1, 8), row(2, 1, 7) }, 2).Id, 1, "passou: ele voa")
	t.eq(R.Shoe({ row(3, 1, 7), row(1, 1, 7) }, 99).Id, 1, "quem o tinha saiu, e há empate: o terreno menor, sempre o mesmo")
	t.eq(R.Shoe({ row(1, 1, 5), row(2, 1, nil, { Level = 0 / 0 }) }, nil).Id, 1, "conta torta não ganha")

	-- o servidor diz quando ele muda de esteira (Crown.Board) ----------------------------------------------------------------------------------------
	local Crown = t.require("ServerScriptService/Game/Crown")
	local said, told, shown = {}, {}, 0
	local board = Crown.Board({
		Rows = function(list) shown = #list end,
		Shoe = function(now, before, trained)
			for id = 1, 9 do
				local key = R.Told(now, before, trained, id)
				if key then
					table.insert(told, id .. " " .. key)
				end
			end
			table.insert(said, (if before then before.Id else 0) .. ">" .. (if now then now.Id else 0) .. (if trained then "!" else ""))
		end,
	})
	local function step(...)
		said, told = {}, {}
		board.Step({ ... })
		return table.concat(said, ",")
	end
	t.eq(step(row(1, 1, 0), row(2, 1, 0)) .. shown, "2", "ninguém treinou: não há sapato, mas o placar sai")
	t.eq(step(row(1, 1, 1), row(2, 1, 0)), "0>1!", "o primeiro nível treinado: o sapato aparece na esteira dele")
	t.eq(step(row(1, 1, 1), row(2, 1, 1)), "", "empatou: fica")
	t.eq(step(row(1, 1, 1), row(2, 1, 2)), "1>2!", "passou treinando: voa")
	t.eq(step(row(1, 1, 1)), "2>1", "o dono saiu do jogo: vai para o próximo, sem festa")
	t.eq(step(row(1, 1, 1), row(3, 1, 40)), "1>3", "chegou alguém mais rápido: é dele, também sem festa")
	t.eq(step(row(1, 1, 1), { Id = 3, Name = "P3", Plot = 5, Farm = 1, Income = 2, Level = 40 }), "3>3", "o mesmo dono em outro terreno: o sapato vai junto")
	t.eq(step(), "3>0", "ninguém")
	-- quem lê o quê: só quando alguém daqui treinou e passou. Chegar mais rápido não é passar, e um vizinho nem está jogando
	local function words()
		return table.concat(told, ", ")
	end
	step(row(1, 1, 0))
	step(row(1, 1, 5))
	t.eq(words(), "1 SHOE_GOT", "o primeiro a treinar: o tênis é dele")
	t.eq(step(row(1, 1, 5), row(4, 1, 30, { Neighbor = true })), "1>4", "a casa de um vizinho mais rápido apareceu")
	t.eq(words(), "", "ninguém passou ninguém: nada a dizer")
	step(row(1, 1, 5))
	t.eq(words(), "", "o vizinho saiu de cena: o tênis volta, calado")
	t.eq(step(row(1, 1, 5), row(3, 1, 40)), "1>3", "entrou alguém mais rápido")
	t.eq(words(), "", "ele não passou ninguém: já chegou assim")
	t.eq(step(row(1, 1, 41), row(3, 1, 40)), "3>1!", "agora sim: treinou e passou")
	t.eq(words(), "1 SHOE_GOT, 3 SHOE_LOST", "os dois leem")
	step(row(1, 1, 42), row(3, 1, 40))
	t.eq(words(), "", "continuou treinando: sem repetir")
	step({ Id = 1, Name = "P1", Plot = 6, Farm = 1, Income = 2, Level = 43 }, row(3, 1, 40))
	t.eq(words(), "", "trocou de casa no mesmo passo em que treinou: o tênis já era dele")
	-- a casa dele estava de vizinha com um nível antigo e ele entrou: chegar também não é treinar
	step(row(1, 1, 5), row(4, 1, 2, { Neighbor = true }))
	t.eq(step(row(1, 1, 5), row(4, 1, 30)), "1>4", "o vizinho entrou no jogo, com o nível de verdade")
	t.eq(words(), "", "sem aviso")

	-- com quem correr (o gancho do racha): quem está logo na frente; para o primeiro, quem vem atrás
	do
		local three = { { Id = 1, Name = "A", Plot = 1, Farm = 1, Income = 2, Level = 9 }, { Id = 2, Name = "B", Plot = 2, Farm = 1, Income = 2, Level = 4 }, { Id = -3, Name = "V", Plot = 3, Farm = 1, Income = 2, Level = 6, Neighbor = true } }
		t.eq((R.Rival(three, 2) :: any).Id, -3, "o vizinho logo na frente")
		t.eq((R.Rival(three, 1) :: any).Id, -3, "o primeiro corre com o segundo")
		t.eq((R.Rival(three, -3) :: any).Id, 1, "o do meio, com o da frente")
		t.eq(R.Rival({ three[1] }, 1), nil, "sozinho, com ninguém")
		t.eq(R.Rival(three, 99), nil, "quem não tem casa, com ninguém")
	end

	-- o que cada cartão da janela diz: quem está na frente, o meu lugar e o caminho para passar; sempre "falta tanto", nunca bronca
	do
		local function card(rows, kind, id, holder)
			local c = R.Card(rows, kind, id, holder)
			local words = {}
			for _, key in { "Head", "Line", "Tip" } do
				local line = (c :: any)[key]
				table.insert(words, line and (line.Key .. "(" .. table.concat({ tostring(line.Args.n or ""), tostring(line.Args.of or ""), tostring(line.Args.level or ""), tostring(line.Args.name or "") }, " ") .. ")") or "-")
			end
			return (if c.First then c.First.Id .. "=" .. c.Value else "ninguém") .. " | " .. table.concat(words, " | "), c
		end
		local income = {}
		for level = 1, Config.Farm.MaxLevel do
			income[level] = Formulas.FarmIncome(level)
		end
		local three = { row(1, 3, 2), row(2, 5, 6), row(3, 4, 0) }
		local said, c = card(three, "Farm", 1)
		t.eq(said, ("2=%d | DISPUTE_PLACE(3 3  ) | DISPUTE_GAP(%d   P3) | DISPUTE_NEED(  5 P3)"):format(income[5], income[4] - income[3]), "o terceiro: quanto falta para o da frente DELE e o nível que passa")
		t.eq(c.Mine, income[3], "o meu número, dentro da barra")
		t.check(math.abs(c.Fill - income[3] / income[4]) < 1e-6, "a barra: quanto eu já tenho do que o da frente tem")
		t.eq((card(three, "Farm", 2)), ("2=%d | DISPUTE_FIRST(   ) | DISPUTE_LEAD(%d   P3) | -"):format(income[5], income[5] - income[4]), "o primeiro: a quanto vem o segundo")
		t.eq((card({ row(1, 3, 2) }, "Farm", 1)), ("1=%d | DISPUTE_FIRST(   ) | DISPUTE_ALONE(   ) | -"):format(income[3]), "sozinho no servidor")
		t.eq((card({ row(1, 3, 2), row(2, 3, 2) }, "Farm", 1)), ("1=%d | DISPUTE_FIRST(   ) | DISPUTE_TIE(   P2) | DISPUTE_NEED(  4 P2)"):format(income[3]), "empatado: um nível resolve")
		local top = LevelBook.Open
		t.eq((card({ row(1, 3, 2), row(2, top, 2) }, "Farm", 1)), ("2=%d | DISPUTE_PLACE(2 2  ) | DISPUTE_GAP(%d   P2) | DISPUTE_TOP(   P2)"):format(income[top], income[top] - income[3]), "o da frente já está no último nível")
		t.eq((card({ row(1, top, 2), row(2, top, 2) }, "Farm", 1)), ("1=%d | DISPUTE_FIRST(   ) | DISPUTE_TIE(   P2) | -"):format(income[top]), "os dois no máximo: nada mais a subir")
		t.eq((card(three, "Farm", 99)), ("2=%d | - | - | -"):format(income[5]), "quem ainda não tem casa só vê o placar")
		-- a esteira: o primeiro é quem está com o tênis de ouro, e sem ninguém treinado não há primeiro
		local function kmh(level)
			return R.Value(row(1, 1, level), "Speed")
		end
		t.eq((card(three, "Speed", 1, 2)), ("2=%d | DISPUTE_PLACE(2 3  ) | DISPUTE_GAP(%d   P2) | DISPUTE_NEED(  7 P2)"):format(kmh(6), kmh(6) - kmh(2)), "a esteira, em km/h")
		t.eq((card({ row(1, 1, 0), row(2, 1, 0) }, "Speed", 1, 0)), "ninguém | DISPUTE_NONE(   ) | - | DISPUTE_START(   )", "ninguém treinou: o convite")
		t.eq((card({ row(1, 1, 4), row(2, 1, 4) }, "Speed", 1, 2)), ("2=%d | DISPUTE_PLACE(1 2  ) | DISPUTE_TIE(   P2) | DISPUTE_NEED(  5 P2)"):format(kmh(4)), "empatado com quem já tinha o tênis: ele fica lá até eu passar")
		t.eq((card({ row(1, 1, 4), row(2, 1, 4) }, "Speed", 2, 2)), ("2=%d | DISPUTE_FIRST(   ) | DISPUTE_TIE(   P1) | DISPUTE_NEED(  5 P1)"):format(kmh(4)), "e para o dono dele")
		t.eq((card({}, "Farm", 1)), "ninguém | - | - | -", "o placar ainda não chegou")
	end

	-- o que vem do servidor: nada torto chega à tela ----------------------------------------------------------------------------------------------
	t.eq(#R.Clean("lixo") .. " " .. #R.Clean({ 1, "x", { Id = 1 }, { Id = 2, Name = "B", Plot = 2, Farm = 1, Income = 2 } }), "0 1", "só linhas inteiras")
end
