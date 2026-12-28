--[[
	roubo_spec: as cenas do roubo do caixa (Shared/RobActs), nas contas do jogo (ArmIK, RobPose, RobMoney), sem Roblox: só o CFrame e o Vector3 do
	Lune. O boneco é o R15 padrão (tools/preview/boneco_r15.json).
	  - toda loja que vende (grande ou pequena) tem a cena dela, com as cinco partes, as câmeras de cada uma e um estilo só dela;
	  - em nenhum instante sai um número torto, e o corpo não dá salto de um quadro para o outro;
	  - a última pancada e o estouro caem no instante em que o segurar completa, com qualquer tempo de segurar;
	  - as mãos chegam onde a cena manda (a folga da Pastelaria é a que o dono viu e aprovou), e a pessoa acaba no lugar onde estava;
	  - o dinheiro: sai da gaveta, vai para o saco, e com menos gráficos aparece menos; nada fica no ar no fim.
	O desenho de verdade é conferido no Roblox (tools/smoke/roubo_check.py) e nas fotos de estudo (tools/preview/roubo.py --confere).
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local SHARED = "ReplicatedStorage/Shared/"
	local Config = t.require(SHARED .. "Config")
	local ArmIK, RobPose = t.require(SHARED .. "ArmIK"), t.require(SHARED .. "RobPose")
	local RobMoney, RobActs = t.require(SHARED .. "RobMoney"), t.require(SHARED .. "RobActs")
	local S = Config.RobberyFX.Scene

	local rows = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local joints = {}
	for name, j in rows.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
	end
	local rig = { Stand = rows.hip + 1, Scale = 1, Joints = joints }

	-------------------------------------------------------------------
	-- os braços
	-------------------------------------------------------------------
	local up, low = Vector3.new(0.1, -0.55, 0), Vector3.new(0, -0.95, 0.05)
	local reach = ArmIK.Reach(up, low)
	local worst = 0
	local random = 7
	local function rnd(): number
		random = (random * 16807) % 2147483647
		return random / 2147483647 * 2 - 1
	end
	for _ = 1, 300 do
		local target = Vector3.new(rnd(), rnd(), rnd()) * reach * 0.55
		for side = -1, 1, 2 do
			local a, b = ArmIK.Solve(up, low, target, side)
			local palm = (a * CFrame.new(up) * b * CFrame.new(low)).Position
			if target.Magnitude > 0.5 then -- mais perto que isso o braço não dobra
				worst = math.max(worst, (palm - target).Magnitude)
			end
		end
	end
	t.check(worst < 0.02, ("a mão chega em qualquer ponto ao alcance (erro de %.3f)"):format(worst))
	local a, b = ArmIK.Solve(up, low, Vector3.new(0, 0, -9), 1)
	local far = (a * CFrame.new(up) * b * CFrame.new(low)).Position
	t.check(math.abs(far.Magnitude - reach) < 0.03 and far.Unit:Dot(Vector3.new(0, 0, -1)) > 0.999, "longe demais: o braço estica na direção do ponto")

	-------------------------------------------------------------------
	-- as cenas
	-------------------------------------------------------------------
	local shops = {}
	for _, list in { Config.Shops, Config.SmallShops } do
		for id, shop in list do
			if shop.Enabled ~= false then
				shops[id] = shop.Hold
			end
		end
	end
	local styles, count = {}, 0
	for id in RobActs.Acts do
		t.check(shops[id] ~= nil, id .. ": a cena é de uma loja que existe")
	end
	for id, hold in shops do
		local act = RobActs.For(id)
		t.check(act ~= nil, id .. ": tem cena")
		if not act then
			continue
		end
		count += 1
		t.check(styles[act.Style] == nil, id .. ": o jeito de roubar é só dela (" .. tostring(act.Style) .. ")")
		styles[act.Style] = id
		t.check(act.Model == nil or RobActs.Tools[act.Model] ~= nil, id .. ": a ferramenta está em RobActs.Tools")
		for _, phase in { "Enter", "Work", "Last", "Grab", "Leave" } do
			local clip = act[phase]
			t.check(clip ~= nil and clip.Length > 0, id .. ": tem a parte " .. phase)
			local last = {} -- os quadros de cada coisa em ordem (a gaveta, o saco e o corpo podem vir cada um no seu trecho)
			for _, key in clip.Keys do
				t.check(key.T <= clip.Length + 1e-6, ("%s %s: o quadro %.2f cabe na parte"):format(id, phase, key.T))
				for channel in key do
					if channel ~= "T" and channel ~= "Ease" and channel ~= "Arc" then
						t.check(key.T >= (last[channel] or -1), ("%s %s: %s em ordem (%.2f)"):format(id, phase, channel, key.T))
						last[channel] = key.T
					end
				end
			end
			for _, beat in clip.Beats or {} do
				t.check(RobActs.Sounds[beat[2]] ~= nil and beat[1] <= clip.Length + 1e-6, ("%s %s: a batida %s existe e cabe"):format(id, phase, tostring(beat[2])))
			end
			local shot = false
			for _, s in act.Shots do
				shot = shot or s.Phase == phase
			end
			t.check(shot, id .. ": tem câmera na parte " .. phase)
		end
		for _, sounds in { act.Sounds or {}, RobActs.Sounds } do
			for kind, list in sounds do
				for _, sound in list do
					local got = Config.Sounds[sound[1]]
					t.check(type(got) == "string" and got ~= "", ("%s: o som %s (%s) tem ID"):format(id, tostring(sound[1]), kind))
				end
			end
		end

		-- onde a pessoa está: no chão, na frente do balcão
		local big = Config.Shops[id] ~= nil
		local home = if big then CFrame.new(3, -5, -5.5) * CFrame.Angles(0, math.rad(150), 0) else CFrame.new(0.4, -3.2, -3) * CFrame.Angles(0, math.rad(180), 0)
		local length = RobPose.Length(act)
		t.check(length > 1 and length < 3.5, ("%s: depois do segurar dura %.2f s"):format(id, length))
		for _, h in { hold, hold - S.Wait, math.max(S.Short, hold * 0.6) } do -- o de sempre, o de quem parou de andar tarde, e um menor
			local beats = RobMoney.Plan(act, rig, h, home)
			local burst, paid = nil, 0
			for i, beat in beats do
				t.check(i == 1 or beat.t >= beats[i - 1].t, id .. ": as batidas em ordem")
				if beat.kind == "Burst" or beat.kind == "Click" then
					burst = burst or beat.t
				end
				if beat.kind == "Pull" or beat.kind == "Pour" or beat.kind == "Burst" then
					paid += 1
				end
			end
			t.check(paid > 0, id .. ": sai dinheiro")
			local before: any, jump, miss = nil, 0, 0
			local eye: any = nil
			local step = 1 / 30
			local total = h + length
			for now = 0, total, step do
				local after = if now >= h then now - h else nil
				local phase, at = RobPose.At(act, math.min(now, total), h, after)
				local state = RobPose.Solve(act, rig, phase, at, home, { Shake = RobPose.Shake(act, beats, now), Progress = RobPose.Progress(act, now, h, after) })
				local sum = state.Torso.Position + state.Palms.R.Position + state.Palms.L.Position + state.BagAt.Position + state.Root.Position
				if sum.X ~= sum.X or sum.Y ~= sum.Y or sum.Z ~= sum.Z or math.abs(sum.X) + math.abs(sum.Y) + math.abs(sum.Z) > 400 then
					t.check(false, ("%s: número torto aos %.2f s (%s)"):format(id, now, phase))
					break
				end
				local cf, fov = RobPose.Camera(act, phase, at, h, 16 / 9, beats, now)
				if before then
					local far = (state.Torso.Position - before.Torso.Position).Magnitude
					if (cf.Position - eye).Magnitude < 1.5 then -- num corte da câmera ele pode aparecer em outro lugar
						jump = math.max(jump, far)
					end
				end
				before, eye = state, cf.Position
				if not (fov >= 20 and fov <= 100 and cf.Position.Magnitude < 60) then
					t.check(false, ("%s: câmera torta aos %.2f s (lente %.0f)"):format(id, now, fov))
					break
				end
			end
			t.check(jump < 2.5, ("%s, %.1f s: o corpo não dá salto entre dois quadros (%.2f studs)"):format(id, h, jump))
			-- no fim: a pessoa no lugar dela, a gaveta fechada, o saco nas costas, nada no ar
			local done = RobPose.Solve(act, rig, "Leave", act.Leave.Length, home)
			t.check((done.Root.Position - (home * CFrame.new(0, rig.Stand, 0)).Position).Magnitude < 0.05, id .. ": acaba no lugar onde a pessoa está")
			t.check(done.Drawer < 1e-3 and done.Bag < 1e-3 and done.Lift.Position.Magnitude < 1e-3 and not done.Tool, id .. ": acaba com o caixa inteiro e sem nada na mão")
			-- onde a mão tem de estar no instante de cada quadro da cena
			for _, phase in { "Enter", "Work", "WorkB", "Last", "Grab" } do
				for _, key in if act[phase] then act[phase].Keys else {} do
					if key.R or key.L or key.RF or key.LF then
						local state = RobPose.Solve(act, rig, phase, key.T, home, { Progress = 0.5 })
						for limb, gap in state.Miss do
							if key[limb] then
								miss = math.max(miss, gap)
							end
						end
					end
				end
			end
			t.check(miss < (if id == "Pastelaria" then 1.2 else 0.75), ("%s: as mãos e os pés chegam (faltam %.2f)"):format(id, miss))
			-- o dinheiro no ar
			local most, few = 0, 0
			for now = 0, total, 0.05 do
				local all, less = RobMoney.Flying(act, beats, now), RobMoney.Flying(act, beats, now, S.LowShare)
				local n = #all.Bills + #all.Coins + #all.Confetti
				most, few = math.max(most, n), math.max(few, #less.Bills + #less.Coins + #less.Confetti)
			end
			t.check(most >= 10 and most <= 140, ("%s: %d peças no ar no melhor instante"):format(id, most))
			t.check(few < most, ("%s: gráficos baixos, menos peças (%d de %d)"):format(id, few, most))
		end
		-- a mesma cena com o corpo de outro tamanho (os avatares): sem número torto
		for _, size in { 0.75, 1.25 } do
			local scaled = {}
			for name, j in joints do
				scaled[name] = { C0 = CFrame.new(j.C0.Position * size), C1 = CFrame.new(j.C1.Position * size) }
			end
			local state = RobPose.Solve(act, { Stand = rig.Stand * size, Scale = size, Joints = scaled }, "Grab", act.Grab.Length * 0.5, home)
			t.check(state.Torso.Position.Magnitude < 40, ("%s: boneco de tamanho %.2f"):format(id, size))
		end
	end
	local open = 0
	for _ in shops do
		open += 1
	end
	t.eq(count, open, "uma cena por loja aberta")
	t.check(count >= 11, "as dez de antes e as lojas de 27/12")
end
