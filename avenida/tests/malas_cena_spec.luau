-- As malas em movimento: o Zé Gazua na bancada (Shared/MalaPose), as peças simples (MalaLook) e as quatro cenas de abrir (MalaActs), só com contas.
return function(t)
	local roblox = require("@lune/roblox")
	local serde = require("@lune/serde")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Acts = t.require("ReplicatedStorage/Shared/MalaActs")
	local Look = t.require("ReplicatedStorage/Shared/MalaLook")
	local Pose = t.require("ReplicatedStorage/Shared/MalaPose")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local C = Config.Malas

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end

	-- o boneco R15 padrão, o mesmo das fotos
	local file = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json"))
	local joints = {}
	for name, j in file.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	local prize = Vector3.new(1.4, 1.4, 1)
	local RIG = { Stand = file.hip + 1, Scale = 1, Joints = joints, Item = prize }
	local HOME = CFrame.new(0.5, -Pose.Top, -4.5)

	-- as peças simples: todo modelo do contrato tem as suas, no tamanho combinado ----------------------------------------------
	for _, kind in C.Order do
		local size = Pose.Box(Look, nil, "Mala" .. kind)
		t.check(size.X <= 2.35 and size.Y <= 1.75 and size.Z <= 1.4, "mala " .. kind .. " cabe no lugar dela: " .. tostring(size))
		t.eq(#Pose.Locks[kind], C.Kinds[kind].Locks, kind .. ": um ponto por cadeado")
		local labels = {}
		for _, p in Look.Get("Mala" .. kind) do
			labels[p.Label] = true
		end
		for n = 1, C.Kinds[kind].Locks do
			t.check(labels["Cadeado" .. n], kind .. ": tem o Cadeado" .. n)
		end
		t.check(labels.Tampa and labels.Alca and labels.Brilho and labels.Corpo, kind .. ": corpo, tampa, alça e brilho")
	end
	for _, id in C.Finds do
		t.check(#(Look.Get("Achado" .. id.Id) or {}) > 0, "achado " .. id.Id .. " tem peças")
	end
	for _, name in { "ZeGazua", "MalaBancada", "GazuaFerro", "GazuaMartelo", "GazuaEstetoscopio", "MalaBolada" } do
		t.check(#(Look.Get(name) or {}) > 0, name .. " tem peças")
	end
	for _, name in Look.Names() do
		t.check(name == "MalaBolada" or Config.Models[name] ~= nil, name .. " está no Config.Models")
	end

	-- a rotina do Zé: em qualquer hora, dentro da bancada, com todas as juntas no lugar ----------------------------------------
	local seen = {}
	for i = 0, 1200 do
		local clock = i * 0.413
		for _, case in { { { 1, 2, 3 }, {} }, { {}, { 3 } }, { { 1 }, { 3 } }, { {}, {} } } do
			local pose, tool = Pose.Idle(clock, case[1], case[2])
			t.check(math.abs(pose.X) < 3.75, "o Zé não sai de trás da bancada: x = " .. tostring(pose.X))
			local ze = Pose.Frames(pose, tool)
			t.check(finite(ze.At), "pose em ordem")
			for label, cf in ze.Moves do
				t.check(finite(cf), "junta em ordem: " .. label)
			end
		end
		seen[(Pose.Job(math.floor(clock / Pose.Cycle), { 1, 2, 3 }, {}))] = true
	end
	for _, name in { "Ouvir", "Gazua", "Martelo", "Cochilo" } do
		t.check(seen[name], "o Zé faz de tudo: " .. name)
	end
	t.eq((Pose.Job(3, {}, { 2 })), "Pronta", "mala pronta: ele mostra")
	-- o mesmo relógio dá a mesma pose para todo mundo
	local a, b = Pose.Idle(1234.5, { 1, 2 }, {}), Pose.Idle(1234.5, { 1, 2 }, {})
	for k, v in a do
		t.eq(b[k], v, "igual para todos: " .. k)
	end

	-- as quatro cenas ---------------------------------------------------------------------------------------------------------
	local before = 0
	for _, kind in C.Order do
		local len = Acts.Length[kind]
		t.eq(len, ({ Comum = 2.6, Rara = 3.4, Epica = 4.4, Lendaria = 5.8 })[kind], kind .. ": a duração combinada")
		t.check(len > before, kind .. ": quanto mais rara, mais comprida")
		before = len
		t.check(Acts.Grab[kind] < len, kind .. ": o prêmio chega na mão antes do fim")
		local bursts = 0
		for _, beat in Acts.Beats[kind] do
			t.check(beat[1] >= 0 and beat[1] <= len, kind .. ": batida dentro da cena")
			t.check(Acts.Sounds[beat[2]] ~= nil, kind .. ": som da batida " .. beat[2])
			if beat[2] == "Lock" or beat[2] == "Slow" then
				bursts += 1
			end
		end
		t.eq(bursts, C.Kinds[kind].Locks, kind .. ": um estouro por cadeado")
		-- o salão: a câmera nunca atravessa parede, chão nem teto
		local M = Layout.Malas
		local room = CFrame.new(M.X, 0, M.Z) * CFrame.Angles(0, math.rad(M.Yaw), 0) * Pose.Slot(2)
		for slot = 1, 3 do
			for _, aspect in { 16 / 9, 4 / 3, 2.1 } do
				for step = 0, 60 do
					local now = len * step / 60
					local s = Acts.At(kind, now, { Slot = slot, Rig = RIG, Home = HOME, Aspect = aspect, Prize = prize })
					t.check(finite(s.Camera) and finite(s.Case) and finite(s.Prize) and finite(s.Other), kind .. ": números em ordem em " .. now)
					t.check(s.Fov > 25 and s.Fov < 100, kind .. ": lente " .. s.Fov)
					local eye = (room * s.Camera).Position
					local R = Layout.Room
					t.check(eye.X > R.X0 + 0.6 and eye.X < R.X1 - 0.6 and eye.Z < R.Z1 - 0.6 and eye.Z > R.Z0 + 0.6 and eye.Y > 0.3 and eye.Y < R.H - 0.5,
						string.format("%s em %.2f: a câmera dentro do salão (%.1f, %.1f, %.1f)", kind, now, eye.X, eye.Y, eye.Z))
					t.check(s.Dim >= 0 and s.Dim <= 0.95 and s.Glare >= 0 and s.Glare <= 1, kind .. ": escuro e clarão de 0 a 1")
					local low = Acts.At(kind, now, { Slot = slot, Rig = RIG, Home = HOME, Aspect = aspect, Prize = prize, Low = true })
					t.check(#s.Draw.Parts <= 190 and #s.Draw.Shafts <= 60 and #s.Draw.Lamps <= 8, string.format("%s em %.2f: %d peças, %d feixes, %d luzes", kind, now, #s.Draw.Parts, #s.Draw.Shafts, #s.Draw.Lamps))
					t.check(#low.Draw.Parts <= #s.Draw.Parts, kind .. ": gráficos leves nunca desenham mais")
					for _, p in s.Draw.Parts do
						t.check(finite(p.At), kind .. ": peça em ordem")
					end
				end
			end
		end
		-- no começo está tudo trancado; no fim, os cadeados estão no chão, a tampa aberta e o prêmio na mão
		local first = Acts.At(kind, 0, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize })
		local last = Acts.At(kind, len, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize })
		for n = 1, C.Kinds[kind].Locks do
			t.eq(first.Moves["Cadeado" .. n], nil, kind .. ": cadeado no lugar no começo")
			local lock = last.Case * last.Moves["Cadeado" .. n] * Vector3.new(Pose.Locks[kind][n][1], Pose.Locks[kind][n][2], Pose.Locks[kind][n][3])
			t.check(lock.Y < -Pose.Top + 0.9, kind .. ": cadeado " .. n .. " caiu no chão: y = " .. lock.Y)
		end
		t.check(first.PrizeScale < 0.6 and math.abs(last.PrizeScale - 1) < 1e-3, kind .. ": o prêmio nasce pequeno dentro da mala e termina inteiro")
		t.check(first.Prize.Position.Magnitude < 1, kind .. ": o prêmio começa dentro da mala")
		t.check(last.Prize.Position.Y > -1 and last.Prize.Position.X > 0.4, kind .. ": o prêmio termina com a pessoa")
		-- parado (menos movimento): só a tampa e o prêmio
		local calm = Acts.Calm(kind, Acts.CalmLength)
		t.check(finite(calm.Prize) and calm.PrizeScale > 0.99 and calm.Moves.Tampa ~= nil, kind .. ": sem cinema, a tampa abre e o prêmio aparece")
	end
	-- a escolhida pula para o meio, e a do meio pula para o lugar dela
	local s = Acts.At("Rara", 0.6, { Slot = 3, Rig = RIG, Home = HOME, Prize = prize })
	t.check(math.abs(s.Case.Position.X) < 0.2 and math.abs(s.Other.Position.X - Pose.Slots[3]) < 0.05, "a troca de lugar das malas")
	-- a Lendária: o Zé some embaixo da bancada (só as orelhas), e volta batendo palma
	local hidden = Pose.Frames(Acts.At("Lendaria", 1.6, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Ze)
	local eye = hidden.At * hidden.Moves.OlhoE * Vector3.new(Pose.Joints.OlhoE[1], Pose.Joints.OlhoE[2], Pose.Joints.OlhoE[3])
	local ear = hidden.At * hidden.Moves.OrelhaE * Vector3.new(Pose.Joints.OrelhaE[1], Pose.Joints.OrelhaE[2] + 0.55, Pose.Joints.OrelhaE[3])
	t.check(eye.Y < Pose.Top - 0.1, "Lendária: os olhos do Zé ficam escondidos: y = " .. eye.Y)
	t.check(ear.Y > Pose.Top + 0.05, "Lendária: as orelhas ficam de fora: y = " .. ear.Y)
	t.check((Acts.At("Lendaria", 5.6, { Slot = 2, Rig = RIG, Home = HOME, Prize = prize }).Ze.Y or 0) > -0.1, "Lendária: ele volta")
end
