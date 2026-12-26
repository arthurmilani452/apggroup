--[[ GuardPose (Task 23): qual animação o segurança toca, e o Config que o corpo R15 e a animação leem ]]
return function(t)
	local GuardPose = t.require("ReplicatedStorage/Shared/GuardPose")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local A = Config.Animations.Guard

	-- IDs: as animações R15 padrão do Roblox (as do Animate do boneco; conferidas no guards_check.py)
	t.eq(A.Idle, "rbxassetid://507766388", "Idle")
	t.eq(A.Walk, "rbxassetid://913402848", "Walk")
	t.eq(A.Run, "rbxassetid://913376220", "Run")
	-- o AttackInput só toca IDs em texto: a tabela Guard nunca é confundida com um ID
	t.check(type(Config.Animations.Guard) == "table", "Guard é tabela")
	for _, name in { "GrabCash", "Carry", "Dizzy", "Punch", "Melee", "Throw", "Shoot" } do
		t.check(type(Config.Animations[name]) == "string", "Animations." .. name .. " continua texto")
	end

	-- tonto: nada toca
	local pose, rate = GuardPose.Pick(A, 15, true)
	t.eq(pose, nil, "tonto não toca nada")
	pose = GuardPose.Pick(A, 0, true)
	t.eq(pose, nil, "tonto parado também não")

	-- parado
	pose, rate = GuardPose.Pick(A, 0, false)
	t.eq(pose, "Idle", "parado")
	t.eq(rate, 1, "Idle em 1x")
	t.eq((GuardPose.Pick(A, A.MoveAbove - 0.01, false)), "Idle", "quase parado")
	t.eq((GuardPose.Pick(A, 0 / 0, false)), "Idle", "NaN conta como parado")

	-- andando e correndo, com a velocidade da animação acompanhando o corpo
	pose, rate = GuardPose.Pick(A, A.WalkRef, false)
	t.eq(pose, "Walk", "andando")
	t.check(math.abs(rate - 1) < 1e-9, "Walk em 1x na WalkRef")
	pose, rate = GuardPose.Pick(A, A.RunRef, false)
	t.eq(pose, "Run", "correndo")
	t.check(math.abs(rate - 1) < 1e-9, "Run em 1x na RunRef")
	t.eq((GuardPose.Pick(A, A.RunAbove - 0.01, false)), "Walk", "logo abaixo de RunAbove anda")
	t.eq((GuardPose.Pick(A, A.RunAbove, false)), "Run", "em RunAbove corre")
	pose, rate = GuardPose.Pick(A, 1000, false)
	t.eq(pose, "Run", "muito rápido corre")
	t.eq(rate, A.MaxRate, "velocidade da animação no teto")
	pose, rate = GuardPose.Pick(A, A.MoveAbove, false)
	t.eq(pose, "Walk", "começou a andar")
	t.eq(rate, A.MinRate, "velocidade da animação no piso")

	-- folga (Task 24): com a pose de agora, a troca só vem depois de passar do limite por Hysteresis
	local band = A.Hysteresis
	t.check(type(band) == "number" and band > 0 and band < A.MoveAbove * 2, "Hysteresis entre 0 e 2x MoveAbove")
	t.eq((GuardPose.Pick(A, A.RunAbove - band / 2, false, "Run")), "Run", "correndo, um pouco abaixo de RunAbove continua correndo")
	t.eq((GuardPose.Pick(A, A.RunAbove - band - 0.01, false, "Run")), "Walk", "correndo, bem abaixo de RunAbove volta a andar")
	t.eq((GuardPose.Pick(A, A.RunAbove + band / 2, false, "Walk")), "Walk", "andando, um pouco acima de RunAbove continua andando")
	t.eq((GuardPose.Pick(A, A.RunAbove + band + 0.01, false, "Walk")), "Run", "andando, bem acima de RunAbove corre")
	t.eq((GuardPose.Pick(A, A.MoveAbove + band / 2, false, "Idle")), "Idle", "parado, um pouco acima de MoveAbove continua parado")
	t.eq((GuardPose.Pick(A, A.MoveAbove - band / 2, false, "Walk")), "Walk", "andando, um pouco abaixo de MoveAbove continua andando")
	t.eq((GuardPose.Pick(A, 0, false, "Run")), "Idle", "correndo e parou de vez")
	t.eq((GuardPose.Pick(A, 15, true, "Run")), nil, "tonto não toca nada, com qualquer pose de antes")

	-- cada segurança na velocidade do Config (12 a 34,5): todos correm, o pasteleiro devagarinho, e a perna de ninguém passa do ritmo do mais rápido de sempre
	for kind, def in Config.Guards do
		pose, rate = GuardPose.Pick(A, def.Speed, false)
		t.eq(pose, "Run", "pose de " .. kind)
		t.check(rate > 0.8 and rate <= A.MaxRate and A.MaxRate <= 2.2, "a animação de " .. kind .. " não vira correria de desenho: " .. rate)
	end
	-- e a polícia, a mais rápida de todos: o passo acompanha o corpo até o teto, e dali em diante fica nele (a perna não vira ventilador)
	for zone, speed in Config.Police.Speed do
		pose, rate = GuardPose.Pick(A, speed, false)
		t.eq(pose, if speed < A.RunAbove then "Walk" else "Run", "o policial da zona " .. zone .. " corre")
		t.check(math.abs(rate - math.min(speed / A.RunRef, A.MaxRate)) < 1e-9, "zona " .. zone .. ": o passo casa com o chão, até o teto")
	end

	-- visual: todo tipo de segurança tem roupa e cores válidas
	local L = Config.GuardLook
	t.eq(L.BuildTimeout, 5, "prazo do R15 (s)")
	t.eq(L.SlowRetryAfter, 60, "descanso depois de uma demora do R15 (s)")
	-- o PathfindingService precisa caber o segurança mais alto (o da Joalheria, ~5,7 studs com a escala 1,05)
	t.check(Config.GuardAI.AgentHeight >= 6, "AgentHeight cabe o corpo R15")
	t.check(Config.GuardAI.AgentRadius > 0, "AgentRadius")
	t.check(#L.Skins >= 3, "paleta de pele")
	local function color(c: any, label: string)
		t.check(type(c) == "table" and #c == 3, label .. " é { R, G, B }")
		for _, v in c do
			t.check(type(v) == "number" and v >= 0 and v <= 255 and v == math.floor(v), label .. " de 0 a 255")
		end
	end
	for i, c in L.Skins do
		color(c, "Skins[" .. i .. "]")
	end
	color(L.Shoes, "Shoes")
	color(L.Gold, "Gold")
	color(L.Dark, "Dark")
	-- as cores que a roupa feita por código usa (a do Police e a do Riot são a do Security; a do FBI, a do Suit: a reserva
	-- quando a peça do Blender não chega, parte C, Task 8)
	local need = {
		Security = { "Vest", "Band", "Hat" },
		Police = { "Hat" },
		Riot = { "Vest", "Band", "Hat", "Gloves" },
		Chef = { "Hat", "Apron", "Scarf" },
		Lifeguard = { "Hat", "Whistle", "Tube" },
		Suit = { "Collar", "Tie" },
		FBI = { "Collar", "Tie" },
		House = { "Skin", "Shoes" }, -- os da casa do jogador (Config.HomeGuards)
		Robot = { "Hat", "Gloves", "Panel", "Screen", "Steel", "Bill", "Sock", "Slipper" }, -- os do Banco Cofrão
	}
	local kinds = {}
	for kind in Config.Guards do
		table.insert(kinds, kind)
	end
	table.insert(kinds, "Policial") -- a patrulha da polícia (parte C) monta com o GuardBody, fora do Config.Guards
	for _, kind in kinds do
		local look = L.Kinds[kind]
		t.check(look ~= nil, "GuardLook.Kinds." .. kind)
		if look then
			color(look.Shirt, kind .. ".Shirt")
			color(look.Pants, kind .. ".Pants")
			t.check(need[look.Outfit] ~= nil, kind .. ": roupa conhecida " .. tostring(look.Outfit))
			for _, field in need[look.Outfit] or {} do
				color(look[field], kind .. "." .. field)
			end
			if look.Scale then
				t.eq(#look.Scale, 3, kind .. ".Scale tem altura, largura e profundidade")
				for _, v in look.Scale do
					-- os da casa são de desenho animado: a vovó pequenina, o Tonhão um armário
					t.check(v >= (if look.Outfit == "House" then 0.75 else 0.9) and v <= (if look.Outfit == "House" then 1.35 else 1.2), kind .. ".Scale perto de 1")
				end
			end
		end
	end
	-- o GDD 7.3: pasteleiro de branco com chapéu de cozinheiro, salva-vidas de vermelho e amarelo
	t.eq(L.Kinds.Pasteleiro.Outfit, "Chef")
	t.eq(L.Kinds.SalvaVidas.Outfit, "Lifeguard")
	t.check(L.Kinds.SalvaVidas.Shorts == true and L.Kinds.SalvaVidas.ShortSleeves == true, "salva-vidas de bermuda e manga curta")
	-- a farda nova (spec C.1): Policial no Posto e na patrulha, tropa de choque nos Eletrônicos, agente do FBI na Joalheria
	t.eq(L.Kinds.Posto.Outfit, "Police")
	t.eq(L.Kinds.Policial.Outfit, "Police")
	t.eq(L.Kinds.Eletronicos.Outfit, "Riot")
	t.eq(L.Kinds.Joalheria.Outfit, "FBI")
	-- cada peça do Blender de um tipo tem a linha dela (o membro existe no R15 padrão) e o ponto, o giro em graus
	for kind, look in L.Kinds do
		for _, name in look.Gear or {} do
			local row = L.Gear[name]
			t.check(row ~= nil and L.R15[row.Part] ~= nil, kind .. ": " .. name .. " com linha no Gear e membro no R15")
			t.check(row ~= nil and #row.Offset == 3 and #row.Rot == 3, kind .. ": " .. name .. " com Offset e Rot")
		end
	end
end
