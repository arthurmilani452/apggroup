-- As animações do corpo por código (Shared/BodyClips): os nomes do contrato, os quadros, o tempo, o peso e as curvas
local luau = require("@lune/luau")

return function(t)
	-- uma cópia só deste teste: outros testes juntam clipes ao módulo de todos (a entrega do presente, os pedestres), e a ordem em que rodam muda de máquina para máquina
	local B = luau.load(t.readFile("avenida/src/ReplicatedStorage/Shared/BodyClips.luau"), { debugName = "BodyClips" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")

	local JOINTS = {
		Root = true, Waist = true, Neck = true,
		RightShoulder = true, RightElbow = true, RightWrist = true, LeftShoulder = true, LeftElbow = true, LeftWrist = true,
		RightHip = true, RightKnee = true, RightAnkle = true, LeftHip = true, LeftKnee = true, LeftAnkle = true,
	}
	local NAMES = {
		"Punch", "Melee", "Throw", "Shoot", "Carry", "GrabCash", "Dizzy", "ThrowSmoke", "DropBanana", "Slip", "NetHop", "SkateOn", "SkateRide",
		"SkateFall", "HideJump", "HideOut", "SewerDown", "SewerUp", "Escaped", "VipPose", "Leap", "SewerPeek", "Shrug",
		"HomeKey", "HomeSneak", -- entrando em casa
		"DiveReady", "Dive", "DiveDown", "Brace", "Pant", "Stumble", -- a perseguição da polícia
		"HandsUp", "Panic", "CountCash", "CoinFlip", "LookAround", "TipToe", "Winded", "RollLand", "CheerPunch", "CheerRain", "KneeSlide", "ChineloDance",
		"WheelSit", "ParasolFly", -- a Roda das Frutas
		"Estalo", -- a vingança: entrou na casa de quem roubou ele
		"PetDog", -- o carinho no cachorro da casa
	}
	local LOOPS = {
		Carry = true, Dizzy = true, NetHop = true, SkateRide = true, HomeSneak = true, Brace = true, Pant = true, HandsUp = true, Panic = true, CountCash = true, TipToe = true, Winded = true,
		WheelSit = true, ParasolFly = true,
	}

	-- os 45 clipes do contrato, só eles, cada um com o lugar do ID do dono em Config.Animations
	local count = 0
	for name in B.Clips do
		count += 1
		t.check(table.find(NAMES, name) ~= nil, "clipe a mais: " .. name)
		t.check(type(Config.Animations[name]) == "string", "Config.Animations." .. name .. " (o lugar do ID) precisa existir")
	end
	t.eq(count, #NAMES)

	for _, name in NAMES do
		local clip = B.Get(name)
		t.check(clip ~= nil, "falta o clipe " .. name)
		t.eq(clip.Looped == true, LOOPS[name] == true, name .. ": laço")
		t.check(#clip.Keys >= 3, name .. ": quadros de menos")
		t.eq(clip.Keys[1].T, 0, name .. ": começa no zero")
		t.eq(clip.Keys[#clip.Keys].T, clip.Length, name .. ": o último quadro é o fim")
		local last = -1
		for i, key in clip.Keys do
			t.check(key.T > last, name .. ": quadros fora de ordem")
			last = key.T
			t.check(i == 1 or key.Ease == "Spline" or B.Eases[key.Ease] ~= nil, name .. ": Ease desconhecido no quadro " .. i)
			for joint, pose in key.Pose do
				t.check(JOINTS[joint] == true, name .. ": junta que não existe: " .. joint)
				t.check(#pose == 3 or (joint == "Root" and #pose == 6), name .. ": pose de " .. joint)
				-- toda junta nasce no quadro 0 (senão ela pularia no meio do clipe)
				t.check(clip.Keys[1].Pose[joint] ~= nil, name .. ": " .. joint .. " precisa estar no primeiro quadro")
				-- cotovelo não dobra para trás, joelho não dobra para a frente
				if string.find(joint, "Elbow") then
					t.check(pose[1] >= 0 and pose[1] <= 145, name .. ": cotovelo " .. pose[1])
				elseif string.find(joint, "Knee") then
					t.check(pose[1] <= 0 and pose[1] >= -145, name .. ": joelho " .. pose[1])
				end
			end
		end
		if clip.HoldAt then
			t.check(clip.HoldAt > 0 and clip.HoldAt < clip.Length and clip.HoldFrom < clip.HoldAt, name .. ": espera")
		end
	end

	-- laço sem tranco: o último quadro é igual ao primeiro, e a velocidade também continua (a curva dá a volta)
	for name in LOOPS do
		local clip = B.Get(name)
		local a, b = B.Sample(clip, 0), B.Sample(clip, clip.Length)
		local e = 1e-4
		local a2, b2 = B.Sample(clip, e), B.Sample(clip, clip.Length - e)
		for joint, v in a do
			for k = 1, 6 do
				t.check(math.abs(v[k] - b[joint][k]) < 1e-9, name .. ": o laço não fecha em " .. joint)
				local slopeA, slopeB = (a2[joint][k] - v[k]) / e, (b[joint][k] - b2[joint][k]) / e
				t.check(math.abs(slopeA - slopeB) < 0.02, name .. ": tranco na volta do laço em " .. joint)
			end
		end
	end

	-- os golpes só pegam braços e tronco: as pernas seguem com a animação de andar
	for _, name in { "Punch", "Melee", "Throw", "Shoot", "Carry", "GrabCash", "ThrowSmoke", "DropBanana", "Escaped", "Panic", "CountCash", "CoinFlip", "LookAround", "HomeKey", "Estalo" } do
		for joint in B.Sample(B.Get(name), 0) do
			t.check(joint ~= "Root" and not string.find(joint, "Hip") and not string.find(joint, "Knee") and not string.find(joint, "Ankle"), name .. " mexe nas pernas: " .. joint)
		end
	end
	-- e cabem no tempo de recarga de cada arma (o golpe seguinte não corta o de antes)
	for id, w in Config.Weapons do
		local clip = B.Get(B.ForWeapon(id, w.Kind))
		t.check(clip.Length <= w.Cooldown, id .. ": a animação (" .. clip.Length .. " s) é maior que a recarga (" .. tostring(w.Cooldown) .. " s)")
	end

	t.eq(B.ForWeapon("Soco", "Melee"), "Punch")
	t.eq(B.ForWeapon("Chinelo", "Ranged"), "Throw")
	t.eq(B.ForWeapon("Pistola", "Ranged"), "Shoot")
	t.eq(B.ForWeapon("TacoMadeira", "Melee"), "Melee")

	-- todo clipe que mexe o corpo inteiro termina de pé, no lugar
	for _, name in { "Slip", "SkateFall", "HideOut", "SewerUp", "DiveDown", "Stumble", "RollLand", "CheerPunch", "CheerRain", "KneeSlide", "ChineloDance", "PetDog" } do
		local clip = B.Get(name)
		local root = B.Sample(clip, clip.Length).Root
		for k = 1, 6 do -- uma volta inteira (a cambalhota, o giro) é o mesmo lugar
			t.check(if k > 3 then root[k] == 0 else math.abs(math.sin(root[k])) < 1e-9 and math.cos(root[k]) > 0, name .. ": acaba fora do lugar")
		end
	end

	-- o tempo: natural, esticado e com espera
	local punch, slip, dizzy = B.Get("Punch"), B.Get("Slip"), B.Get("Dizzy")
	t.eq(B.Duration(punch), punch.Length)
	t.eq(B.Duration(punch, nil, 2), punch.Length / 2)
	t.eq(B.Duration(punch, 1), 1)
	t.eq(B.Duration(dizzy), math.huge)
	t.eq(B.Duration(dizzy, 3), 3)
	t.eq(B.Duration(punch, 0 / 0), punch.Length, "lixo não vale")
	t.eq(B.Duration(punch, -1, 0), punch.Length, "lixo não vale")
	local at, weight, done = B.Cursor(punch, 0.2)
	t.eq(at, 0.2)
	t.eq(weight, 1)
	t.eq(done, false)
	t.eq((B.Cursor(punch, 0.5, 1)), punch.Length / 2, "esticado por igual")
	at, weight, done = B.Cursor(punch, punch.Length)
	t.eq(done, true)
	t.eq(weight, 0)
	-- escorregar por 3 s: cai na velocidade certa, espera deitado e levanta na velocidade certa
	t.eq((B.Cursor(slip, 0.4, 3)), 0.4)
	local extra = 3 - slip.Length
	for i = 0, 20 do
		local mid = B.Cursor(slip, slip.HoldAt + extra * i / 20, 3)
		t.check(mid >= slip.HoldFrom - 1e-9 and mid <= slip.HoldAt + 1e-9, "na espera ele fica deitado")
	end
	t.check(math.abs(B.Cursor(slip, 3 - 0.3, 3) - (slip.Length - 0.3)) < 1e-9, "levanta no fim")
	t.eq((B.Cursor(slip, 0.5, 1)), slip.Length / 2, "mais curto que ele: encolhe por igual")
	-- laço: dá a volta e, com segundos, acaba
	t.check(math.abs(B.Cursor(dizzy, dizzy.Length * 2 + 0.3) - 0.3) < 1e-9)
	t.eq(select(3, B.Cursor(dizzy, 1000)), false)
	t.eq(select(3, B.Cursor(dizzy, 3, 3)), true)
	t.eq((B.Cursor(punch, punch.Length * 2 + 0.1, nil, nil, true)) < punch.Length, true, "looped no pedido vale")
	-- o peso entra e sai suave, sem passar de 0 a 1, e até um clipe de 0,1 s chega a 1
	for _, seconds in { 0.1, 0.44, 3 } do
		local top, before = 0, 0
		for i = 0, 3000 do
			local _, w = B.Cursor(punch, seconds * i / 3000, seconds)
			t.check(w >= 0 and w <= 1 and math.abs(w - before) < 0.35, "peso aos saltos")
			before = w
			top = math.max(top, w)
		end
		t.check(top > 0.98, "o clipe curto não chega a aparecer")
	end

	-- a pose: nos quadros é exata, no meio nunca é NaN, e a tabela é reaproveitada
	local pose = B.Sample(punch, 0.17)
	t.check(math.abs(math.deg(pose.RightShoulder[1]) - 96) < 1e-6, "o golpe esticado")
	t.eq(B.Sample(punch, 0.2, pose), pose)
	for _, name in NAMES do
		local clip = B.Get(name)
		for i = 0, 60 do
			for joint, v in B.Sample(clip, clip.Length * i / 60) do
				for k = 1, 6 do
					t.check(v[k] == v[k] and math.abs(v[k]) < 10, name .. "/" .. joint .. " fora da conta")
				end
			end
		end
	end

	-- R6: só as juntas que o boneco antigo tem
	t.eq(B.R6("RightShoulder"), "Right Shoulder")
	t.eq(B.R6("Root"), "RootJoint")
	t.eq(B.R6("RightElbow"), nil)
	local old = B.ToR6(B.Sample(B.Get("HideJump"), 0))
	t.check(math.abs(math.deg(old["Right Hip"][1]) - (55 - 85 / 2)) < 1e-6, "metade da dobra do joelho vai para o quadril")
	t.eq(old.RootJoint[5], -0.4)
	t.eq(old["RightElbow"], nil)
	t.eq(math.deg(old.Neck[1]), 16, "o pescoço não ganha dobra nenhuma")
end
