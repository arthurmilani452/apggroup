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
	t.check(R.Film("Farm", Config.Farm.MaxLevel), "o último nível da máquina tem câmera")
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
