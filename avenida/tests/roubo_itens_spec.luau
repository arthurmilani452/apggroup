--[[
	roubo_itens_spec: as cenas do roubo dos itens das vitrines (Shared/RobItems), nas contas do jogo, sem Roblox (só o CFrame e o Vector3 do Lune),
	com o tamanho de verdade de cada item (o models.json do Blender).
	  - cada raridade tem o jeito dela: quatro nas lojas grandes, três nas lojinhas, um estilo para cada; o que não é loja não tem cena;
	  - com cada item: nenhum número torto, o corpo não dá salto, as mãos chegam, e o item acaba nas costas (some da mão) com tudo guardado;
	  - o estouro (ou o destrancar) cai no instante em que o segurar completa, com qualquer tempo de segurar;
	  - a câmera espelhada é a mesma do outro lado; com menos gráficos voam menos cacos.
	O desenho de verdade é conferido no Roblox (tools/smoke/roubo_check.py) e nas fotos de estudo (tools/preview/roubo.py <Loja>:<slot> --confere).
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local Config = t.require(SHARED .. "Config")
	local RobPose, RobMoney = t.require(SHARED .. "RobPose"), t.require(SHARED .. "RobMoney")
	local RobActs, RobItems = t.require(SHARED .. "RobActs"), t.require(SHARED .. "RobItems")
	local S = Config.RobberyFX.Scene

	local joints = {}
	local body = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	for name, j in body.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
	end
	local sizes = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) :: any do
		sizes[row.name] = row
	end

	-- cada raridade com o jeito dela
	local styles, count = {}, 0
	for _, case in { { "Pastelaria", { "Comum", "Raro", "Epico", "Lendario" } }, { "Padaria", { "Comum", "Raro", "Epico" } } } do
		for _, rarity in case[2] do
			local act = RobItems.For(case[1], rarity)
			t.check(act ~= nil, ("%s (%s): tem cena"):format(rarity, case[1]))
			if act then
				count += 1
				t.check(styles[act.Style] == nil, ("%s: o jeito %s é só dele"):format(rarity, tostring(act.Style)))
				styles[act.Style] = true
				t.check(RobItems.Acts[act.Style] == act, act.Style .. ": o nome da cena é o estilo dela")
			end
		end
	end
	t.eq(count, 7, "sete cenas")
	t.check(RobItems.For(nil, nil) == nil and RobItems.For("Pastelaria", nil) == nil, "sem loja ou sem raridade, sem cena")
	t.check(RobItems.For("Padaria", "Lendario") == nil, "lojinha não tem Lendário")
	for name, act in RobActs.Acts do
		t.check(styles[act.Style] == nil, name .. ": o jeito do caixa não se repete na vitrine")
	end

	-- a forma de cada cena
	for name, act in RobItems.Acts do
		for _, tool in { act.Model or false, act.Prop or false } do
			t.check(not tool or RobActs.Tools[tool] ~= nil, ("%s: %s está em RobActs.Tools"):format(name, tostring(tool)))
		end
		for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab", "Leave" } do
			local clip = act[phase]
			if not clip then
				t.check(phase == "Work" or phase == "WorkB", name .. ": tem a parte " .. phase)
				continue
			end
			local last = {}
			for _, key in clip.Keys do
				t.check(key.T <= clip.Length + 1e-6, ("%s %s: o quadro %.2f cabe na parte"):format(name, phase, key.T))
				for channel in key do
					if channel ~= "T" and channel ~= "Ease" and channel ~= "Arc" then
						t.check(key.T >= (last[channel] or -1), ("%s %s: %s em ordem (%.2f)"):format(name, phase, channel, key.T))
						last[channel] = key.T
					end
				end
			end
			for _, beat in clip.Beats or {} do
				t.check(RobActs.Sounds[beat[2]] ~= nil and beat[1] <= clip.Length + 1e-6, ("%s %s: a batida %s existe e cabe"):format(name, phase, tostring(beat[2])))
			end
			local shot = phase == "WorkB"
			for _, s in act.Shots do
				shot = shot or s.Phase == phase
			end
			t.check(shot, ("%s: tem câmera na parte %s"):format(name, phase))
		end
		for kind, list in act.Sounds or {} do
			t.check(RobActs.Sounds[kind] ~= nil, ("%s: a batida %s existe"):format(name, kind))
			for _, sound in list do
				local got = Config.Sounds[sound[1]]
				t.check(type(got) == "string", ("%s: o som %s (%s) tem a chave no Config.Sounds"):format(name, tostring(sound[1]), kind)) -- ("" = ainda não subiu)
			end
		end
	end

	-- cada item de verdade, na cena dele
	for _, file in { "LootSpots", "SmallLootSpots" } do
		for _, spot in t.require(SHARED .. file) :: any do
			local act = RobItems.For(spot.ShopId, spot.Rarity)
			if not act then
				continue
			end
			local big = file == "LootSpots"
			local id = spot.ShopId .. ":" .. spot.Slot .. " " .. spot.Item
			local row = sizes[if big then "Item" .. spot.Item else spot.Item]
			if not row and Config.Models[spot.Item] == nil then -- loja de 27/12 com o modelo a caminho: a medida combinada com a arte (até 3 studs)
				row = { min = { -1.3, 0, -1.3 }, max = { 1.3, 2.6, 1.3 } }
			end
			t.check(row ~= nil, id .. ": o modelo está no models.json")
			local low = if big then 0.3 else 0 -- (o desenho dos itens das lojas grandes flutua 0,3 acima da origem dele)
			local size = Vector3.new(row.max[1] - row.min[1], row.max[2] - low, row.max[3] - row.min[3])
			local rig = { Stand = body.hip + 1, Scale = 1, Joints = joints, Item = size }
			local floor = if not big then -3.2 elseif spot.Rarity == "Lendario" then -4.4 else -4
			local home = CFrame.new(0.7, floor, -4.3) * CFrame.Angles(0, math.rad(172), 0)
			local hold, length = Config.Loot.Hold[spot.Rarity] or act.Hold, RobPose.Length(act) -- (a cena ao vivo do Lendário traz o dela)
			t.check(length > 1 and length < 3.2, ("%s: depois do segurar dura %.2f s"):format(id, length))
			for _, h in { hold, hold - S.Wait } do
				local beats = RobMoney.Plan(act, rig, h, home)
				local open = false
				for i, beat in beats do
					t.check(i == 1 or beat.t >= beats[i - 1].t, id .. ": as batidas em ordem")
					open = open or (beat.t >= h - 0.02 and beat.t <= h + 0.75)
				end
				t.check(open, id .. ": acontece alguma coisa logo que o segurar completa")
				local before: any, eye: any, jump, leap, when = nil, nil, 0, 0, 0
				local total = h + length
				for now = 0, total, 1 / 30 do
					local after = if now >= h then now - h else nil
					local phase, at = RobPose.At(act, now, h, after)
					local state = RobPose.Solve(act, rig, phase, at, home, { Shake = RobPose.Shake(act, beats, now), Progress = RobPose.Progress(act, now, h, after) })
					local sum = state.Torso.Position + state.Palms.R.Position + state.Palms.L.Position + state.Root.Position
					for _, cf in { state.Item or CFrame.identity, state.Prop or CFrame.identity, state.Tool or CFrame.identity } do
						sum += cf.Position + cf.LookVector
					end
					for _, line in state.Lines do
						sum += line[1] + line[2]
					end
					local cf, fov = RobPose.Camera(act, phase, at, h, 16 / 9, beats, now)
					local mirror = RobPose.Camera(act, phase, at, h, 16 / 9, beats, now, true)
					sum += cf.Position + cf.LookVector
					if sum.X ~= sum.X or sum.Y ~= sum.Y or sum.Z ~= sum.Z or math.abs(sum.X) + math.abs(sum.Y) + math.abs(sum.Z) > 900 then
						t.check(false, ("%s: número torto aos %.2f s (%s)"):format(id, now, phase))
						break
					end
					if not (state.ItemScale > 0 or phase == "Grab" or phase == "Leave" or phase == "Last") or state.ItemScale > 1.001 then
						t.check(false, ("%s: tamanho do item torto aos %.2f s (%.2f)"):format(id, now, state.ItemScale))
						break
					end
					if not (fov >= 20 and fov <= 100 and cf.Position.Magnitude < 60) then
						t.check(false, ("%s: câmera torta aos %.2f s (lente %.0f)"):format(id, now, fov))
						break
					end
					local a, b = cf.Position, mirror.Position
					if math.abs(a.X + b.X) > 0.75 or math.abs(a.Y - b.Y) > 0.75 or math.abs(a.Z - b.Z) > 0.75 then -- (a tremida é a mesma dos dois lados)
						t.check(false, ("%s: a câmera espelhada está em outro lugar aos %.2f s"):format(id, now))
						break
					end
					if before and (cf.Position - eye).Magnitude < 1.5 then -- num corte da câmera ele pode aparecer em outro lugar
						local step = (state.Torso.Position - before.Torso.Position).Magnitude
						if step > jump then
							jump, when = step, now
						end
						if state.Item and before.Item then
							leap = math.max(leap, (state.Item.Position - before.Item.Position).Magnitude)
						end
					end
					before, eye = state, cf.Position
				end
				t.check(jump < 2.5, ("%s, %.1f s: o corpo não dá salto entre dois quadros (%.2f studs aos %.2f s)"):format(id, h, jump, when))
				t.check(leap < 3, ("%s, %.1f s: o item também não (%.2f studs)"):format(id, h, leap))
				-- no fim: a pessoa no lugar dela, o item já nas costas (some daqui), tudo guardado
				local done = RobPose.Solve(act, rig, "Leave", act.Leave.Length, home)
				t.check((done.Root.Position - (home * CFrame.new(0, rig.Stand, 0)).Position).Magnitude < 0.05, id .. ": acaba no lugar onde a pessoa está")
				t.check(not done.Item and not done.Prop and not done.Tool and #done.Lines == 0 and done.Beams < 0.02, id .. ": acaba com o item nas costas e sem nada na mão")
				-- as mãos e os pés, no instante de cada quadro
				local miss, where = 0, ""
				for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab" } do
					for _, key in if act[phase] then act[phase].Keys else {} do
						local state = RobPose.Solve(act, rig, phase, key.T, home, { Progress = 0.5 })
						for limb, gap in state.Miss do
							if key[limb] and gap > miss then
								miss, where = gap, ("%s %.2f %s"):format(phase, key.T, limb)
							end
						end
					end
				end
				t.check(miss < 0.9, ("%s: as mãos e os pés chegam (faltam %.2f em %s)"):format(id, miss, where))
				-- o que voa
				local most, few = 0, 0
				for now = 0, total, 0.05 do
					local all, less = RobMoney.Flying(act, beats, now), RobMoney.Flying(act, beats, now, S.LowShare)
					most = math.max(most, #all.Bills + #all.Coins + #all.Confetti + #all.Glass)
					few = math.max(few, #less.Bills + #less.Coins + #less.Confetti + #less.Glass)
				end
				t.check(most <= 140 and (most < 8 or few < most), ("%s: %d peças no ar (%d com menos gráficos)"):format(id, most, few))
			end
		end
	end
end
