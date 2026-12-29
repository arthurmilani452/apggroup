-- BaseUpRules: a festa de "melhorou a base" (as contas; a tela é a conferência ao vivo cenas_check)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/BaseUpRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local B = Config.BaseUp

	-- só o que muda a base faz festa; o resto (arma, travas, visual da máquina) não
	for _, kind in { "House", "Fence", "Farm", "Treadmill" } do
		t.check(R.Kind(kind) ~= nil, kind .. " faz a festa")
	end
	for _, kind in { "Weapon", "Piston", "MintLook", "Stamina", "Escape", "Star" } do
		t.eq(R.Kind(kind), nil, kind .. " não faz a festa")
	end
	t.eq(R.Kind(nil), nil, "sem tipo não quebra")

	-- a câmera: a primeira vez de cada coisa e os níveis grandes; o primeiro nível de cada compra sempre
	local first = { House = 2, Fence = 1, Farm = 2, Treadmill = 2 }
	for kind, level in first do
		t.check(R.Film(kind, level), kind .. ": a primeira vez tem câmera")
	end
	t.check(not R.Film("Farm", 3) and not R.Film("Farm", 7), "os níveis do meio da máquina não tiram o controle")
	t.check(R.Film("Farm", 10), "o último nível da máquina tem câmera")
	t.check(not R.Film("Weapon", 1) and not R.Film("Farm", nil), "compra de outra coisa ou sem nível: sem câmera")
	local many = 0
	for level = 2, Config.Farm.MaxLevel do
		many += if R.Film("Farm", level) then 1 else 0
	end
	t.check(many <= 3, "no máximo 3 cenas em toda a vida da máquina (são " .. many .. ")")

	-- o nível que o jogador tem no State
	t.eq(R.Level("House", { House = 3 }), 3)
	t.eq(R.Level("Fence", {}), 0, "sem cerca = nível 0")
	t.eq(R.Level("Farm", {}), 1)
	t.eq(R.Level("Treadmill", { Treadmill = { Tier = 4, Level = 20 } }), 4, "a esteira conta pela esteira comprada")
	t.eq(R.Level("Treadmill", nil), 0)

	-- os nomes do Built (PlotBuilder): cada peça é de uma compra só, e o cofre e as travas da casa não ficam para trás
	-- a base subindo de nível: caem do céu só as peças que chegam agora, e tremem e somem só as que vão embora
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local C = "_AABBCC"
	for level = 2, 30 do
		t.check(R.Film("Level", level), "todo nível da base tem câmera (o " .. level .. ")")
	end
	t.eq(R.Level("Level", { Farm = 7 }), 7, "o nível da base é o Farm do save")
	t.check(R.Pick("Tower", 1, "P2_Puxadinho" .. C, 2, false), "nível 2: o puxadinho cai")
	t.check(not R.Pick("House", nil, "Parede", 2, false) and not R.Pick("Fence", nil, "Muro" .. C, 2, false), "e o barraco e a cerca ficam onde estão")
	t.check(R.Pick("Fence", nil, "P2_Lampiao" .. C, 2, false) and not R.Pick("Fence", nil, "P2_Lampiao" .. C, 2, true), "o que a cerca ganhou cai; dela nada vai embora")
	t.check(R.Pick("Tower", 1, "P3_Andar" .. C, 3, false) and not R.Pick("Tower", 1, "P2_Puxadinho" .. C, 3, false), "nível 3: só o andar de cima")
	t.check(R.Pick("House", nil, "Parede", 4, false) and R.Pick("Tower", 2, "Corpo" .. C, 4, false) and R.Pick("Gate", nil, "FolhaE" .. C, 4, false), "nível 4: a Pedra troca tudo")
	t.check(R.Pick("Tower", 1, "P2_Puxadinho" .. C, 4, true) and R.Pick("House", nil, "Parede", 4, true), "e a madeira vai embora")
	t.check(R.Pick("Tower", 3, "Corpo" .. C, 7, false) and not R.Pick("Tower", 2, "Corpo" .. C, 7, false), "nível 7: o andar de ferro cai em cima do de pedra")
	t.check(R.Pick("Tower", 2, "Topo_Laje" .. C, 7, true) and not R.Pick("Tower", 2, "Corpo" .. C, 7, true), "e da pedra só o telhado some")
	t.check(not R.Pick("House", nil, "Parede", 15, false) and not R.Pick("House", nil, "Parede", 15, true), "do Aço em diante a casa da frente fica")
	for level = 2, 30 do -- todo nível traz alguma coisa que se vê
		local _, index, step = LevelRules.Ore(level)
		local label = if step == 1 then "Corpo" elseif index <= 2 and step == 3 then "P3_X" else "P" .. step .. "_X"
		t.check(R.Pick("Tower", index, label .. C, level, false), "no nível " .. level .. " cai peça nova")
		if level > 4 and step > 1 then
			t.check(R.Pick("Tower", index, "Parede" .. C, level, false, step - 1) and not R.Pick("Tower", index, "Parede" .. C, level, false, step - 2) and not R.Pick("Tower", index, "Parede" .. C, level, true, step - 2), "e o pavimento dele: só o último")
			t.check(R.Pick("Tower", index, "Topo_Laje" .. C, level, false) and R.Pick("Tower", index, "Topo_Laje" .. C, level, true), "e o telhado sobe junto")
		end
	end
	for _, name in { "Tower", "House", "Casa2", "Door", "Fence", "Gate" } do
		t.check(R.Mine("Level", name), name .. " entra na festa do nível")
	end
	t.check(not R.Mine("Level", "Vault") and not R.Mine("Level", "Mint") and not R.Mine("Level", "Treadmill"), "o cofre, a máquina e a esteira não")

	for name, kind in { House = "House", Casa2 = "House", Door = "House", Porta = "House", Locks = "House", TravaAco = "House", Fence = "Fence", Gate = "Fence", Mint = "Farm", FarmMachine2 = "Farm", Treadmill = "Treadmill" } do
		for _, other in { "House", "Fence", "Farm", "Treadmill" } do
			t.eq(R.Mine(other, name), other == kind, name .. " em " .. other)
		end
	end
	t.check(not R.Mine("House", "Vault"), "o cofre fica no lugar")
	local builder = t.readFile("avenida/src/ServerScriptService/Game/PlotBuilder.luau")
	for _, name in { '"Locks"', '"Treadmill"', '"Mint"', '"FarmMachine"', '"Fence"', '"Gate"', '"Door"' } do
		t.check(string.find(builder, name, 1, true) ~= nil, "o PlotBuilder ainda monta " .. name)
	end

	-- a antiga: treme cada vez mais, some no puf, nunca volta
	t.eq(R.Old(0).size, 1)
	t.check(R.Old(0).shake < 0.01 and R.Old(B.Shake * 0.9).shake > R.Old(B.Shake * 0.4).shake, "treme cada vez mais")
	t.eq(R.Old(B.Shake + B.Puff).size, 0, "sumiu no fim do puf")
	t.eq(R.Old(99).size, 0)

	-- a nova: começa no alto, só desce, bate, amassa, quica e assenta exatamente no lugar e no tamanho
	for kind, row in B.Kinds do
		local top = R.New(R.Drop(), row.Height, row.Hop, row.Spread)
		t.check(math.abs(top.lift - row.Height) < 0.01, kind .. " começa no alto")
		local last = math.huge
		for i = 0, 20 do
			local s = R.New(R.Drop() + B.Fall * i / 20.001, row.Height, row.Hop, row.Spread)
			t.check(s.lift <= last + 1e-6 and not s.landed, kind .. " só desce até bater")
			last = s.lift
		end
		local low, high = 1, 0
		for i = 0, 60 do
			local s = R.New(R.Land() + B.Bounce * i / 60, row.Height, row.Hop, row.Spread)
			t.check(s.landed and s.lift >= 0, kind .. " depois de bater não entra no chão")
			low, high = math.min(low, s.tall), math.max(high, s.lift)
		end
		t.check(low < 0.75, kind .. " amassa como borracha")
		t.check(high > row.Hop * 0.8, kind .. " dá o pulo")
		local done = R.New(R.Land() + B.Bounce, row.Height, row.Hop, row.Spread)
		t.check(done.lift == 0 and done.tall == 1 and done.wide == 1, kind .. " assenta no tamanho certo")
		t.check(row.Height > 15 and #row.Film >= 1 and #row.Names >= 1, kind .. " tem os números")
	end
	-- a cerca não pode sair do terreno quando amassa (60 studs, com vizinho do lado)
	local fence = B.Kinds.Fence
	t.check((1 - 0.7) * fence.Spread * 30 < 0.5, "a cerca amassada cresce menos de meio stud para cada lado")
	-- dentro da base pequena (a pessoa em cima): sem altura, a peça só amassa no lugar
	t.eq(R.New(R.Drop(), 0, 0, 0.5).lift, 0)

	-- a máquina dentro de casa: cai de logo embaixo do teto, nunca passa dele, e brota pequena no caminho
	do
		local farm, roof = B.Kinds.Farm, t.require("ReplicatedStorage/Shared/HomeLayout").Room.H
		t.eq(R.Height(farm, 10), farm.Height, "no quintal, a altura de sempre")
		for _, tall in { 3, 6, 9, 13.5, 18 } do
			local high = R.Height(farm, tall, roof)
			t.check(high >= 0 and high <= farm.Height, "altura possível")
			if tall < 15 then
				t.check(high > 4, ("uma máquina de %g ainda cai de algum lugar (%g)"):format(tall, high))
			end
			for i = 0, 200 do
				local s = R.New(R.Drop() + (B.Fall + B.Bounce) * i / 200, high, farm.Hop, farm.Spread, true)
				t.check(tall > 15 or s.lift + tall * s.tall < roof, ("a máquina de %g não fura o teto"):format(tall))
			end
		end
		local first, last = R.New(R.Drop(), 5, 1, 0.5, true), 0
		t.check(math.abs(first.tall - B.Room.Small) < 1e-6 and math.abs(first.wide - B.Room.Small) < 1e-6, "brota pequena")
		for i = 0, 20 do
			local s = R.New(R.Drop() + B.Fall * i / 20.001, 5, 1, 0.5, true)
			t.check(s.wide > last - 0.11, "só cresce (e afina um pouco caindo)")
			last = s.wide
		end
		local whole, grown = R.New(R.Land() - 0.001, 5, 1, 0.5), R.New(R.Land() - 0.001, 5, 1, 0.5, true)
		t.check(math.abs(whole.tall - grown.tall) < 1e-6, "chega no chão do tamanho certo")
		local cut = B.Room.Cut * 2 + B.Room.Look
		t.check(R.Total() + cut < 3, "da rua, ida e volta incluídas, menos de 3 s (" .. R.Total() + cut .. ")")
	end

	-- curta: a cena inteira cabe em menos de 2,6 s
	t.check(R.Total() + B.Blend < 2.6, "curta (" .. R.Total() + B.Blend .. " s)")

	-- o prédio alto na câmera: o alto dele, onde o andar cai, e no fim o prédio inteiro
	do
		local L = B.Kinds.Level
		local small, tall = R.View(38), R.View(205)
		t.check(small.low == 0 and small.tall == 38 and small.whole == nil, "prédio baixo: cabe inteiro, sem recuo")
		t.eq(R.View(8).tall, 20, "o barraco não cola a câmera no chão")
		t.check(tall.low == 205 - L.Window and tall.tall == L.Window and tall.whole == 205, "prédio alto: a janela termina no telhado")
		t.eq(R.Back(R.Land(), L.Pull), 0, "na batida a câmera ainda está perto")
		t.eq(R.Back(R.Total() + L.Pull, L.Pull), 1, "no fim ela vê tudo")
		local last = 0
		for i = 0, 40 do
			local u = R.Back((R.Total() + L.Pull) * i / 40, L.Pull)
			t.check(u >= last and u <= 1, "só recua")
			last = u
		end
		t.check(R.Total() + L.Pull + B.Blend < 3.5, "e continua curta")
	end

	-- as notas: sobem, caem, param no chão e somem
	local luck = { 0.2, 0.7, 0.6, 0.3, 0.8, 0 }
	local _, y0, _, _, _, size0 = R.Note(B.Note, luck, 0, -5)
	t.check(y0 == 0 and size0 == 1, "a nota sai do ponto")
	local _, up = R.Note(B.Note, luck, 0.3, -5)
	t.check(up > 2, "a nota sobe")
	local x, down, z, _, tilt = R.Note(B.Note, luck, 1.6, -5)
	t.check(down == -5 and tilt == 0, "a nota para no chão, deitada")
	t.check(math.sqrt(x * x + z * z) < 16, "e não vai parar no vizinho")
	local _, _, _, _, _, gone = R.Note(B.Note, luck, B.Note.Life + 0.01, -5)
	t.eq(gone, 0, "a nota some")
end
