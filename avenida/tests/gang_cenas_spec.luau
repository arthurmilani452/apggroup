-- As duas cenas da quadrilha em números (Shared/GangActs): o toque de mãos de 1 a 6 bonecos de qualquer tamanho, e o baú que estoura.
return function(t)
	local roblox = require("@lune/roblox")
	local serde = require("@lune/serde")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Acts = t.require("ReplicatedStorage/Shared/GangActs")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	local function finite(cf)
		for _, v in { cf:GetComponents() } do
			if v ~= v or math.abs(v) > 1e4 then
				return false
			end
		end
		return true
	end

	-- o boneco R15 padrão, esticado: `k` = o tamanho todo, `arm` = os braços mais curtos ou mais compridos
	local file = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json"))
	local function rig(k: number, long: number)
		local joints = {}
		for name, j in file.joints do
			local stretch = if string.find(name, "Elbow") or string.find(name, "Wrist") then long else 1
			joints[name] = {
				C0 = CFrame.new(j[3][1] * k, j[3][2] * k * stretch, j[3][3] * k), C1 = CFrame.new(j[4][1] * k, j[4][2] * k * stretch, j[4][3] * k), From = j[1], To = j[2],
			}
		end
		return { Joints = joints, Stand = (file.hip + 1) * k, Scale = k }
	end
	-- onde fica cada peça com aquela pose (as contas do SceneKit.Statue)
	local function place(r, floor, pose)
		local at = { HumanoidRootPart = floor * CFrame.new(0, r.Stand, 0) }
		local left = true
		while left do
			left = false
			for name, j in r.Joints do
				if at[j.From] and not at[j.To] then
					local v = pose[name] or { 0, 0, 0, 0, 0, 0 }
					local turn = CFrame.Angles(v[1], v[2], v[3])
					if j.From == "HumanoidRootPart" then
						turn = CFrame.new(v[4] * r.Scale, v[5] * r.Scale, v[6] * r.Scale) * turn
					end
					at[j.To] = at[j.From] * j.C0 * turn * j.C1:Inverse()
					left = true
				end
			end
		end
		return at
	end
	-- as medidas que a cena pede (as do GangFX.Measure)
	local function measure(r)
		local at = place(r, CFrame.new(), {})
		local joint = (at.UpperTorso * r.Joints.RightShoulder.C0).Position
		local elbow = (at.RightUpperArm * r.Joints.RightElbow.C0).Position
		local palm = at.RightHand.Position
		local hip, ankle = (at.LowerTorso * r.Joints.RightHip.C0).Position, (at.RightLowerLeg * r.Joints.RightAnkle.C0).Position
		return {
			Side = joint.X, Rise = joint.Y, Out = palm.X - joint.X, Upper = joint.Y - elbow.Y, Lower = elbow.Y - palm.Y, Leg = hip.Y - ankle.Y, Tall = at.Head.Y + 0.6 * r.Scale, Scale = r.Scale,
		}
	end

	-- o encontro das mãos ------------------------------------------------------------------------------------------------------------
	local worst, lowest, near = 0, math.huge, math.huge
	local MIX = { { 1, 1 }, { 0.82, 1 }, { 1.2, 1 }, { 1, 0.85 }, { 1.05, 1.25 }, { 0.9, 1.1 } }
	for count = 1, 6 do
		for shift = 0, 5 do
			local rigs, bodies = {}, {}
			for i = 1, count do
				local m = MIX[(i + shift) % #MIX + 1]
				rigs[i] = rig(m[1], m[2])
				bodies[i] = measure(rigs[i])
			end
			local card = Config.Gang.Fx.Card
			local aspect = (card.W[count] - 24) / (card.H - 24)
			for _, still in { false, true } do
				local five = Acts.Five(Acts.Meet, bodies, aspect, still)
				t.eq(#five.Meets, count - 1, "um encontro por dupla de vizinhos")
				local at = {}
				for i, b in five.Bodies do
					at[i] = place(rigs[i], b.Floor, b.Pose)
				end
				for i, meet in five.Meets do
					for k, hand in { [i] = "RightHand", [i + 1] = "LeftHand" } do
						worst = math.max(worst, (at[k][hand].Position - meet).Magnitude)
						near = math.min(near, meet.Y - at[k].Head.Y)
					end
				end
			end
			-- a cena toda: pé que não entra no chão, tudo dentro do quadro e nada pula de um quadro para o outro
			local last
			for n = 0, 80 do
				local s = n / 40
				local five = Acts.Five(s, bodies, aspect)
				for i, b in five.Bodies do
					local at = place(rigs[i], b.Floor, b.Pose)
					for _, foot in { "RightFoot", "LeftFoot" } do
						lowest = math.min(lowest, (at[foot] * Vector3.new(0, -0.156 * bodies[i].Scale, 0)).Y)
					end
					for _, part in { "Head", "RightHand", "LeftHand" } do
						t.check(finite(at[part]), "número quebrado")
						local x, y = Acts.See(at[part].Position, five.Camera, five.Fov, aspect)
						t.check(x > 0.02 and x < 0.98 and y > 0.02 and y < 1, `{count} pessoas, {s} s: {part} do {i} fora do quadro ({x}, {y})`)
					end
					if last then
						t.check((at.RightHand.Position - last[i]).Magnitude < 1.35, `{count} pessoas, {s} s: a mão do {i} pulou {(at.RightHand.Position - last[i]).Magnitude}`)
					end
				end
				last = {}
				for i, b in five.Bodies do
					last[i] = place(rigs[i], b.Floor, b.Pose).RightHand.Position
				end
			end
		end
	end
	t.check(worst < 0.12, "as mãos se encontram: a pior ficou a " .. worst .. " stud do ponto")
	t.check(lowest > -0.12, "o pé não entra no chão: " .. lowest)
	t.check(near > -0.1, "o encontro é no alto, da testa para cima: " .. near)
	do -- o tempo: o estalo só depois do encontro, o cartão entra e sai, e o "menos movimento" não pula
		local one = { measure(rig(1, 1)), measure(rig(1, 1)) }
		t.eq(Acts.Length.Five, 2, "dura 2 s")
		t.eq(Acts.Five(0.3, one, 1.6).Clap, 0, "sem estalo antes do encontro")
		t.check(Acts.Five(Acts.Meet + 0.1, one, 1.6).Clap > 0, "estala no encontro")
		t.eq(Acts.Five(0, one, 1.6).Card, 0, "o cartão nasce do nada")
		t.check(Acts.Five(2, one, 1.6).Card < 0.01 and math.abs(Acts.Five(1.2, one, 1.6).Card - 1) < 1e-6, "fica no lugar e some no fim")
		local a, b = Acts.Five(0.1, one, 1.6, true), Acts.Five(1.7, one, 1.6, true)
		t.eq(a.Bodies[2].Pose.LeftShoulder[1], b.Bodies[2].Pose.LeftShoulder[1], "parado: a mesma pose do começo ao fim")
		t.check(a.Bodies[1].Pose.Root[5] == b.Bodies[1].Pose.Root[5] and a.Card == 1 and a.Clap == 0, "parado: a foto do pulo, sem mola nem estalo")
		local stub = { Side = 1, Rise = 4, Out = 0.5, Upper = 1.34, Lower = 0, Leg = 0, Tall = 5, Scale = 1 } -- o boneco R6
		for n = 0, 40 do
			for _, body in Acts.Five(n / 20, { stub, stub, stub }, 1.6).Bodies do
				for name, v in body.Pose do
					for _, x in v do
						t.check(x == x and math.abs(x) < 10, "R6: " .. name)
					end
				end
			end
		end
	end

	-- o baú ---------------------------------------------------------------------------------------------------------------------------
	t.eq(Acts.Length.Chest, 2.6, "o baú dura 2,6 s")
	local before
	for n = 0, 104 do
		local s = n / 40
		local c = Acts.Chest(s, 16)
		t.eq(#c.Coins, 16, "as moedas")
		for _, cf in c.Coins do
			t.check(finite(cf) and cf.Y > 0.05, "a moeda não entra no chão")
			if s < Acts.Burst then
				t.check(cf.Y < 1.5 and math.abs(cf.X) < 0.1, "antes de abrir, a moeda está dentro do baú")
			end
		end
		t.check(c.At.Y > -1e-6, "o baú não entra no chão")
		if s < Acts.Burst then
			t.check(c.Lid <= math.rad(12) and c.Light == 0 and c.Title == 0 and c.Money == 0, "antes de abrir: a tampa só espia, sem luz nem letreiro")
		end
		if before then
			t.check((c.At.Position - before.At.Position).Magnitude < 1.2 and math.abs(c.BadgeSize - before.BadgeSize) < 0.3, `o baú pulou de um quadro para o outro em {s} s`)
		end
		before = c
	end
	local full = Acts.Chest(2.2, 16)
	t.check(full.Lid > math.rad(105) and full.Count == 1 and full.Title == 1 and full.Money == 1 and full.All == 1, "aberto: o nome, o dinheiro inteiro e o emblema no lugar")
	t.check(Acts.Chest(2.6, 16).All < 0.01, "e some no fim")
	local calm = Acts.Chest(0, 16, true)
	t.check(calm.Lid > math.rad(105) and calm.All == 1 and calm.At.Y == 0 and calm.Leak == 0, "menos movimento: já aberto e parado")
	-- a peça mais alta e a mais larga cabem na câmera, e o emblema fica acima da boca
	local cam = Acts.ChestCamera
	local x, y = Acts.See(full.Badge, cam.At, cam.Fov, 640 / 470)
	t.check(math.abs(x - 0.5) < 0.02 and y > 0.2 and y < 0.45, "o emblema no meio, no alto: " .. y)
	for _, cf in full.Coins do
		local cx, cy = Acts.See(cf.Position, cam.At, cam.Fov, 640 / 470)
		t.check(cx > 0.03 and cx < 0.97 and cy < 0.99, `moeda fora do quadro ({cx}, {cy})`)
	end
	local floor = math.huge
	for _, p in Acts.Box do
		local size, at = p[2], p[3]
		t.check(finite(at) and size.X > 0 and size.Y > 0 and size.Z > 0, "peça do baú quebrada")
		floor = math.min(floor, at.Y - (if p[1] == "Ball" then size.Y / 2 else 0))
	end
	t.check(floor > -0.1, "o baú pousa no chão")
	t.check(#Acts.Box + #Acts.Lid <= 190, "peças demais no baú: " .. #Acts.Box + #Acts.Lid)
	t.check(Config.Gang.Fx.Coins >= 8 and Config.Gang.Fx.Bodies <= Config.Gang.Size, "as medidas das cenas")
end
