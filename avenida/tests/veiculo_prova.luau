--[[
	A prova de um jeito de andar dos veículos da corrida (Shared/RideMoves), igual para os seis: quem chama é o rides_moves_spec e o rides_moves_b_spec.
	    prova(t, { "Bicicleta", ... })
	Monta o boneco R15 de verdade (tools/preview/boneco_r15.json) em quatro corpos, anda um percurso inteiro (parado, arranca, corre, curva, pula, cai, freia,
	para) e mede no boneco MONTADO, não na conta: o pé e a mão que têm de encostar encostam, nada pula de um quadro para o outro, nenhum pé fura o chão.
	Devolve o pior de cada medida, por veículo, e rigOf(tamanho, pernas) -> o corpo para o RideMoves.Solve e quem monta as peças dele a partir das juntas.
]]
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

return function(t, ids: { string }, lax: { [string]: any }?)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/RideMoves")
	local Kit = t.require("ReplicatedStorage/Shared/RideMovesKit")
	local X = Config.FX.Rides
	local body = serde.decode("json", t.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local ORDER = { "Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist", "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle" }

	-- o boneco padrão, em qualquer tamanho; legs = pernas mais curtas ou mais compridas que o resto
	local function rigOf(size: number, legs: number)
		local links = {}
		for name, j in body.joints do
			local k = if string.find(name, "Knee") or string.find(name, "Ankle") then size * legs else size
			links[name] = { C0 = CFrame.new(j[3][1] * size, j[3][2] * k, j[3][3] * size), C1 = CFrame.new(j[4][1] * size, j[4][2] * k, j[4][3] * size) }
		end
		local sole = links.RightAnkle.C1.Position.Y + 0.156 * size
		-- da raiz ao chão: o quadril e a perna deste corpo
		local hip = links.Root.C0.Position.Y - links.Root.C1.Position.Y + links.RightHip.C0.Position.Y
		local leg = (links.RightHip.C1.Position - links.RightKnee.C0.Position).Magnitude + (links.RightKnee.C1.Position - links.RightAnkle.C0.Position).Magnitude + sole
		return R.Rig(links, leg - hip, sole), links, sole
	end

	-- as juntas de volta para as peças do corpo: onde cada uma foi parar de verdade
	local function build(links: any, joints: any): { [string]: any }
		local out = { HumanoidRootPart = CFrame.new() }
		for _, name in ORDER do
			local j = body.joints[name]
			out[j[2]] = out[j[1]] * links[name].C0 * joints[name] * links[name].C1:Inverse()
		end
		return out
	end

	local function finite(cf: any): boolean
		for _, n in { cf:GetComponents() } do
			if n ~= n or math.abs(n) > 1e4 then
				return false
			end
		end
		return true
	end

	-- o percurso: quando, velocidade, curva; os pulos são dados pela velocidade de subida
	local function course(time: number): (number, number)
		local speed = if time < 1 then 0 elseif time < 1.15 then (time - 1) / 0.15 * 42 elseif time < 7 then 42 elseif time < 7.08 then (7.08 - time) / 0.08 * 42 else 0
		local turn = if time > 2.6 and time < 3.1 then 3 elseif time > 3.1 and time < 3.6 then -3 else 0
		return speed, turn
	end
	local JUMPS, G = { 4.4, 5.6 }, 196.2

	local report = {}
	for _, id in ids do
		local loose = (lax or {})[id] or {}
		t.check(R.Has(id), "falta o jeito de andar: " .. id)
		local worst = { foot = 0, hand = 0, step = 0, under = 0, where = "" }
		for b, build_ in { { 1, 1 }, { 0.85, 1 }, { 1.12, 1 }, { 1, 0.92 } } do
			local rig, links, sole = rigOf(build_[1], build_[2])
			local size = build_[1]
			for _, dt in (if b == 1 then { 1 / 60, 1 / 24 } else { 1 / 60 }) do
				local r = R.New(id, 0.3)
				R.Mount(r)
				local time, rise, height, last, seen = 0, 0, 0, nil :: any, {}
				local hop = 1
				while time < 16 do
					time += dt
					local speed, turn = course(time)
					local ground = height <= 0 and rise <= 0
					if JUMPS[hop] and time >= JUMPS[hop] then
						rise, hop, ground = 53, hop + 1, false
					elseif not ground then
						rise -= G * dt
						height = math.max(0, height + rise * dt)
						ground = height <= 0
						rise = if ground then 0 else rise
					end
					R.Step(r, { Speed = speed, Turn = turn, Rise = rise, Ground = ground, Height = height, Gravity = G }, dt, X)
					for name in r.Events do
						seen[name] = (seen[name] or 0) + 1
					end
					local pose = R.Solve(rig, r)
					local parts = build(links, pose.Joints)
					local where = string.format("%s aos %.2f s (corpo %.2f, perna %.2f, %d quadros)", id, time, size, build_[2], math.floor(1 / dt + 0.5))
					for name, cf in parts do
						t.check(finite(cf), where .. ": " .. name .. " sem lugar")
					end
					for name, cf in pose.Moves do
						t.check(finite(cf), where .. ": a peça " .. name .. " sem lugar")
					end
					-- a sola do boneco montado está onde a conta diz, e o pé que tem de encostar encosta
					for _, side in { "Right", "Left" } do
						local on = r.plan[side .. "On"] > 0.99
						local foot = parts[side .. "Foot"] * CFrame.new(0, -(sole - links[side .. "Ankle"].C1.Position.Y), 0)
						local gap = (foot.Position - pose.Feet[side].Position).Magnitude
						if on then
							if gap > worst.foot then
								worst.foot, worst.where = gap, where
							end
							t.check(gap <= (loose.foot or 0.05) * size, where .. ": o pé " .. side .. " não encosta por " .. string.format("%.3f", gap))
						end
						local under = -(foot.Position.Y + rig.Feet)
						worst.under = math.max(worst.under, under)
						t.check(under <= 0.06, where .. ": o pé " .. side .. " fura o chão em " .. string.format("%.3f", under))
						local grip = r.plan[side .. "Hand"] ~= nil and r.plan[side .. "Grip"] > 0.99
						if grip then
							local target = CFrame.new(0, -rig.Feet, 0) * (r.plan[side .. "Hand"] * rig.Scale)
							local miss = (parts[side .. "Hand"].Position - target).Magnitude
							worst.hand = math.max(worst.hand, miss)
							t.check(miss <= (loose.hand or 0.05) * size, where .. ": a mão " .. side .. " não alcança por " .. string.format("%.3f", miss))
						end
					end
					-- nada pula: nenhuma peça do corpo anda mais que isto num quadro (visto da raiz)
					if last and dt < 0.02 then
						for name, cf in parts do
							local hopped = (cf.Position - last[name].Position).Magnitude
							if hopped > worst.step then
								worst.step = hopped
							end
							t.check(hopped <= (loose.step or 0.75) * size, where .. ": " .. name .. " pulou " .. string.format("%.2f", hopped) .. " num quadro")
						end
					end
					last = parts
				end
				t.eq(seen.Go, 1, id .. ": arrancou uma vez"); t.eq(seen.Brake, 1, id .. ": freou uma vez"); t.eq(seen.Pop, 2, id .. ": dois pulos"); t.eq(seen.Land, 2, id .. ": dois pousos")
			end
		end
		-- "menos movimento": a pose de andar, parada
		local rig = rigOf(1, 1)
		local r = R.New(id, 0.6)
		local first
		for i = 1, 40 do
			R.Step(r, { Speed = 40, Turn = if i % 2 == 0 then 3 else -3, Rise = 0, Ground = true, Still = true }, 1 / 30, X)
			local pose = R.Solve(rig, r)
			if first then
				for name, cf in pose.Joints do
					t.check((cf.Position - first.Joints[name].Position).Magnitude < 1e-4 and (cf.LookVector - first.Joints[name].LookVector).Magnitude < 1e-3, id .. ": com menos movimento, " .. name .. " ainda mexe")
				end
				for name, cf in pose.Moves do
					t.check((cf.Position - first.Moves[name].Position).Magnitude < 1e-3, id .. ": com menos movimento, a peça " .. name .. " ainda mexe")
				end
			end
			first = first or pose
		end
		-- a roda gira para a frente e nunca mais depressa que o olho acompanha
		for label in R.Wheels(id) do
			local w = R.New(id)
			for _ = 1, 60 do
				R.Step(w, { Speed = 5, Turn = 0, Rise = 0, Ground = true }, 1 / 60, X)
			end
			local before = w.Wheel[label]
			R.Step(w, { Speed = 5, Turn = 0, Rise = 0, Ground = true }, 1 / 60, X)
			t.check((w.Wheel[label] - before) % (2 * math.pi) > 0.01, id .. ": a roda " .. label .. " gira")
			for _ = 1, 60 do
				R.Step(w, { Speed = 72, Turn = 0, Rise = 0, Ground = true }, 1 / 60, X)
			end
			before = w.Wheel[label]
			R.Step(w, { Speed = 72, Turn = 0, Rise = 0, Ground = true }, 1 / 60, X)
			t.check((w.Wheel[label] - before) % (2 * math.pi) <= X.Spin / 60 + 1e-4, id .. ": a roda " .. label .. " não vira um borrão")
		end
		report[id] = worst
	end
	return report, function(size: number, legs: number)
		local rig, links = rigOf(size, legs)
		return rig, function(joints: any)
			return build(links, joints)
		end
	end
end
