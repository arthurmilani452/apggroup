--[[
	Os seis seguranças das lojas ricas (Config.EliteLook, Shared/EliteClips): todo jeito existe para os seis, o laço emenda, ninguém patina nem afunda, a arma chega na
	pessoa em até 0,1 s, não entra no chão nem mora na frente da cara, a bandeja do Jarbas nunca vira, e no mesmo trio um não se mexe como o outro.
	Os modelos do Blender são conferidos no test_segurancas_elite.py.
]]

-- tipo = { duração mínima, máxima, repete? }
local KINDS = {
	Idle = { 4, 6, true }, Walk = { 1, 4, true }, Run = { 1, 4, true }, Alert = { 0.5, 0.6, false }, SwingA = { 0.45, 0.55, false }, SwingB = { 0.45, 0.55, false },
	Hit = { 0.3, 0.4, false }, Fall = { 1.5, 3, false }, Up = { 0.85, 0.95, false }, Tired = { 0.9, 1.4, true }, Gloat = { 1.5, 1.7, false },
}
local STEPS = { Walk = { 5, 6, 8, 12 }, Run = { 12, 20, 31.5, 34.5, 46 } } -- a que velocidades cada andar toca (studs/s)
local TEAMS = { { 1, 2, 3 }, { 4, 5, 6 } } -- os dois trios
local OWN = { "Idle", "Walk", "Run", "SwingA", "SwingB" } -- o que tem de ser diferente dentro do trio

type V = { number }
type CF = { r: V, o: V }

-- os pontos de cada arma, a partir do cabo e com a ponta para +y (como ela é desenhada no SegurancasElite.py)
local WEAPONS: { [string]: { V } } = {
	Eletronicos1 = { { 0, 0.6, 0 }, { 0, 1.2, 0 }, { 0.42, 2.12, 0 }, { -0.42, 2.12, 0 } }, -- o teclado
	Eletronicos2 = { { 0, 0.4, 0 }, { 0, 0.9, 0 }, { 0.55, 1.55, 0 }, { -0.55, 1.55, 0 }, { 0.67, 1.1, 0 }, { -0.67, 1.1, 0 } }, -- o joystick no fio
	Eletronicos3 = { { 0, 0.8, 0 }, { 0, 1.6, 0 }, { 0.33, 2.64, 0 }, { -0.33, 2.64, 0 } }, -- o pau de selfie com o celular
	Joalheria1 = { { 0.77, 0.1, 0 }, { -0.77, 0.1, 0 }, { 0, 0.1, 0.77 }, { 0, 0.1, -0.77 }, { 0.12, 0.76, -0.08 } }, -- a bandeja (deitada) e a taça
	Joalheria2 = { { 0, 0.6, 0 }, { 0, 1.3, 0 }, { 0.65, 2.2, 0 }, { -0.65, 2.2, 0 }, { 0.8, 1.3, 0 }, { -0.8, 1.3, 0 } }, -- o castiçal
	Joalheria3 = { { 0, 0.5, 0 }, { 0, 1.2, 0 }, { 0, 1.92, 0 } }, -- a sombrinha
}

-- o pano da frente da saia da Duquesa (HipAnagua no SegurancasElite.py), no tamanho dela: { altura, meia largura, fundura, o meio em z }; e a frente da perna, no
-- boneco padrão: a canela e a coxa
local SKIRT = { { 0.66, 0.8, 0.79, 0.05 }, { 0.9, 0.98, 0.95, 0.07 }, { 1.3, 0.96, 0.91, 0.07 }, { 1.66, 0.71, 0.66, 0.03 } }
local LEG = { LowerLeg = { { 0.39, 0.5, -0.18 }, { 0.38, 0.86, -0.23 }, { 0.38, 1.08, -0.23 }, { 0.56, 0.86, -0.15 } }, UpperLeg = { { 0.38, 1.12, -0.24 }, { 0.37, 1.5, -0.31 }, { 0.57, 1.12, -0.15 } } }

-- giro x, depois y, depois z, como as juntas do BodyAnim (CFrame.Angles)
local function turn(x: number, y: number, z: number): V
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
end

local function mul(a: V, b: V): V
	local o = {}
	for r = 0, 2 do
		for c = 1, 3 do
			o[r * 3 + c] = a[r * 3 + 1] * b[c] + a[r * 3 + 2] * b[3 + c] + a[r * 3 + 3] * b[6 + c]
		end
	end
	return o
end

local function rotate(r: V, p: V): V
	return { r[1] * p[1] + r[2] * p[2] + r[3] * p[3], r[4] * p[1] + r[5] * p[2] + r[6] * p[3], r[7] * p[1] + r[8] * p[2] + r[9] * p[3] }
end

local function point(cf: CF, p: V): V
	local q = rotate(cf.r, p)
	return { q[1] + cf.o[1], q[2] + cf.o[2], q[3] + cf.o[3] }
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local BodyClips = t.require("ReplicatedStorage/Shared/BodyClips")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local EliteClips = t.require("ReplicatedStorage/Shared/EliteClips")
	local LOOK = Config.EliteLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 6, "são dois trios")
	for i, id in { "Eletronicos1", "Eletronicos2", "Eletronicos3", "Joalheria1", "Joalheria2", "Joalheria3" } do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem dos seis é contrato")
		t.eq(person.Kind, id:sub(1, -2), id .. ": a loja dele")
		t.check(Config.Guards[person.Kind] ~= nil, id .. ": loja que não existe no Config.Guards")
		t.eq(person.Model, if i <= 3 then "EliGamer" else "EliMordomo", "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Scale[1] >= 0.8 and person.Scale[1] <= 1.22 and person.Scale[2] >= 0.8 and person.Scale[2] <= 1.3, id .. ": não passa na porta")
		t.check(#person.Tool.At == 3 and #person.Tool.Turn == 3, id .. ": falta o lugar ou o giro da arma")
		t.check(Config.Sounds[person.Swing.Sound] ~= nil and person.Swing.Volume > 0 and person.Swing.Volume <= 1 and person.Swing.Speed > 0.5, id .. ": o som da arma")
		t.check(#person.Hat >= 1 and #person.Hat <= 8, id .. ": o que voa quando ele cai")
		-- o corpo inteiro vestido
		local main, limbs = {}, 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(not main[piece.limb] and piece.color ~= nil, id .. ": " .. piece.limb .. " repetido ou sem cor")
				main[piece.limb] = true
				limbs += 1
			end
		end
		t.eq(limbs, 15, id .. ": as 15 peças do corpo")
		t.check(EliteClips.Styles[id] ~= nil, id .. ": sem jeito de se mexer")
		t.check(WEAPONS[id] ~= nil, id .. ": sem arma no teste")
	end
	for _, team in TEAMS do
		local tall, wide, small = LOOK.People[team[1]], LOOK.People[team[2]], LOOK.People[team[3]]
		t.check(tall.Scale[1] / small.Scale[1] > 1.4 and wide.Scale[2] / tall.Scale[2] > 1.4, tall.Kind .. ": o comprido, o largo e o pequeno quase do mesmo tamanho")
	end

	---------------------------------------------------------------- as contas do corpo
	EliteClips.Register(BodyClips.Clips, LOOK)
	-- onde fica cada membro na pose: o giro e o deslocamento do boneco em pé (o do clipe é do boneco padrão: o BodyAnim multiplica pela altura)
	local function solve(person: any, pose: any): { [string]: CF }
		local up, side = person.Scale[1], person.Scale[2]
		local out: { [string]: CF } = { HumanoidRootPart = { r = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }, o = { 0, 0, 0 } } }
		for _, j in joints do
			local at, v, from = { j.at[1] * side, j.at[2] * up, j.at[3] * side }, pose[j.name] or { 0, 0, 0 }, out[j.parent]
			local r = mul(from.r, turn(v[1], v[2], v[3]))
			local a = point(from, { at[1] + (v[4] or 0) * up, at[2] + (v[5] or 0) * up, at[3] + (v[6] or 0) * up })
			local b = rotate(r, at)
			out[j.child] = { r = r, o = { a[1] - b[1], a[2] - b[2], a[3] - b[3] } }
		end
		return out
	end
	local function clipOf(person: any, kind: string): any
		return BodyClips.Clips[EliteClips.Name(person.Id, kind)]
	end
	local function at(person: any, kind: string, seconds: number): { [string]: CF }
		return solve(person, BodyClips.Sample(clipOf(person, kind), seconds, {}))
	end
	-- a sola de um pé: a altura do ponto mais baixo dela, e onde está a ponta do pé ao longo do caminho (z)
	local function sole(person: any, body: { [string]: CF }, side: string): (number, number)
		local k, wide = if side == "Right" then 1 else -1, person.Scale[2]
		local low = math.huge
		for _, x in { 0.2, 0.39, 0.58 } do
			for _, d in { -0.66, -0.4, 0, 0.36 } do
				low = math.min(low, point(body[side .. "Foot"], { x * k * wide, 0, d * wide })[2])
			end
		end
		return low, point(body[side .. "Foot"], { 0.39 * k * wide, 0, -0.66 * wide })[3]
	end
	-- o cabo da arma (e o meio da outra mão, no mesmo lugar do outro lado) no boneco em pé
	local function palm(person: any, side: string): V
		local grip = person.Tool.At
		return { (if side == "Right" then 1 else -1) * grip[1] * person.Scale[2], 1.65 * person.Scale[1], grip[3] * person.Scale[2] }
	end
	-- os pontos da arma no mundo, e o giro dela
	local function weapon(person: any, body: { [string]: CF }): ({ V }, V)
		local tool = person.Tool
		local grip = point(body.RightHand, { tool.At[1] * person.Scale[2], tool.At[2] * person.Scale[1], tool.At[3] * person.Scale[2] })
		local r = mul(body.RightHand.r, turn(math.rad(tool.Turn[1]), math.rad(tool.Turn[2]), math.rad(tool.Turn[3])))
		local list = {}
		for i, p in WEAPONS[person.Id] do
			local q = rotate(r, p)
			list[i] = { grip[1] + q[1], grip[2] + q[2], grip[3] + q[3] }
		end
		return list, r
	end

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind in EliteClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	for _, person in LOOK.People do
		for kind, rule in KINDS do
			local name = EliteClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.check(EliteClips.Kinds[kind] and clip ~= nil and name:sub(1, 3) == "Eli", "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] and clip.Length <= rule[2], ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			local lowest, hips, palms, tip, tipAt, covered = math.huge, math.huge, math.huge, math.huge, 0, 0
			for i = 0, 80 do
				local when = math.min(clip.Length * i / 80, clip.Length - 1e-5)
				local pose = BodyClips.Sample(clip, when, {})
				for joint, v in pose do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for _, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
					end
				end
				local body = solve(person, pose)
				for _, side in { "Right", "Left" } do
					lowest = math.min(lowest, (sole(person, body, side)))
					palms = math.min(palms, point(body[side .. "Hand"], palm(person, side))[2])
				end
				hips = math.min(hips, point(body.LowerTorso, { 0, 1.62 * person.Scale[1], 0.2 * person.Scale[2] })[2])
				-- a arma: nunca dentro do chão, e quase nunca entre a cara e quem olha de frente
				local eyes, hides = point(body.Head, { 0, 3.4 * person.Scale[1] + 0.72 * person.Head, -0.6 * person.Head }), false
				for _, p in weapon(person, body) do
					if p[2] < tip then
						tip, tipAt = p[2], when
					end
					hides = hides or (math.abs(p[1] - eyes[1]) < 0.42 * person.Head and math.abs(p[2] - eyes[2]) < 0.3 * person.Head and p[3] < eyes[3])
				end
				covered += if hides then 1 / 81 else 0
			end
			t.check(lowest > -0.07, ("%s: a sola entra %.2f no chão"):format(name, -lowest))
			t.check(lowest < 0.12, ("%s: nunca encosta no chão (%.2f)"):format(name, lowest))
			t.check(hips > 0, ("%s: o traseiro entra no chão (%.2f)"):format(name, hips))
			t.check(palms > 0.12, ("%s: a mão entra no chão (%.2f)"):format(name, palms))
			t.check(tip > -0.02, ("%s: a arma entra %.2f no chão, em %.2f s"):format(name, -tip, tipAt))
			t.check(covered < (if clip.Looped then 0.06 else 0.2), ("%s: a arma fica na frente da cara (%.0f%% do tempo)"):format(name, 100 * covered))
			if clip.Looped then
				local a, b = BodyClips.Sample(clip, 0, {}), BodyClips.Sample(clip, clip.Length - 1e-4, {})
				for joint, v in a do
					for k, n in v do
						t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
					end
				end
			end
		end
	end

	---------------------------------------------------------------- o pé não patina, no passeio e na corrida
	for _, person in LOOK.People do
		for kind, speeds in STEPS do
			local clip = clipOf(person, kind)
			local steady = EliteClips.Rate(person, kind, 20) / 20
			for _, speed in speeds do
				local rate = EliteClips.Rate(person, kind, speed)
				t.check(math.abs(rate / speed - steady) < 1e-6, ("%s%s: a %.1f studs/s o passo não acompanha"):format(person.Id, kind, speed))
				t.check(rate > 0.5 and rate < 7, ("%s%s: %.1f passadas por segundo"):format(person.Id, kind, rate))
			end
			-- quanto a sola escorrega: enquanto está no chão, a ponta do pé anda para trás na velocidade em que o corpo vai para a frente
			local rate, speed, duty = EliteClips.Rate(person, kind, 30), 30, EliteClips.Styles[person.Id][kind].Duty
			for _, side in { "Right", "Left" } do
				local worst, high, air = 0, 0, 0
				for step = 0, clip.Length - 1 do
					local start = step + (if side == "Right" then 0 else 0.5)
					local from = 0
					for i = 0, 24 do
						local low, z = sole(person, at(person, kind, (start + duty * i / 24) % clip.Length), side)
						from = if i == 0 then z else from
						worst = math.max(worst, math.abs(z - from - speed * duty * i / 24 / rate))
						high = math.max(high, low)
					end
					air = math.max(air, (sole(person, at(person, kind, (start + (1 + duty) / 2) % clip.Length), side)))
				end
				t.check(worst < 0.12, ("%s%s: o pé %s escorrega %.2f studs"):format(person.Id, kind, side, worst))
				t.check(high < 0.12, ("%s%s: o pé %s sai %.2f do chão na hora de pisar"):format(person.Id, kind, side, high))
				t.check(air > (if kind == "Run" then 0.15 else 0.08) * person.Scale[1], ("%s%s: o pé %s arrasta (%.2f)"):format(person.Id, kind, side, air))
			end
		end
		t.eq(EliteClips.Rate(person, "Idle", 30), 1, "o que não anda tem o tempo dele")
		t.eq(EliteClips.Rate({ Id = "Ninguem", Scale = { 1, 1 } }, "Run", 30), 1, "quem não existe não quebra a conta")
	end

	---------------------------------------------------------------- os golpes: a arma chega na pessoa em até 0,1 s, vinda de longe, e volta
	for _, person in LOOK.People do
		for _, kind in { "SwingA", "SwingB" } do
			local clip = clipOf(person, kind)
			-- (a pessoa está na frente dele, a uns 3 studs, e é da altura do peito ao topo da cabeça)
			local function reach(when: number): (boolean, { V })
				local list = weapon(person, at(person, kind, when))
				for _, p in list do
					if p[3] < -1.55 - 0.35 * person.Scale[1] and math.abs(p[1]) < 0.95 and p[2] > 1.2 and p[2] < 5.4 then
						return true, list
					end
				end
				return false, list
			end
			local first: number?, start = nil, weapon(person, at(person, kind, 0))
			for i = 0, 20 do
				if not first and reach(0.1 * i / 20) then
					first = 0.1 * i / 20
				end
			end
			t.check(first ~= nil, ("%s%s: a arma não chega na pessoa em 0,1 s"):format(person.Id, kind))
			t.check(first == nil or first > 0.01, ("%s%s: o golpe já começa dentro da pessoa"):format(person.Id, kind))
			local hit, far = weapon(person, at(person, kind, 0.08)), 0
			for i, p in hit do
				far = math.max(far, math.sqrt((p[1] - start[i][1]) ^ 2 + (p[2] - start[i][2]) ^ 2 + (p[3] - start[i][3]) ^ 2))
			end
			t.check(far > 2, ("%s%s: o golpe não tem embalo (%.1f studs)"):format(person.Id, kind, far))
			t.check(clip.In <= 0.05, person.Id .. kind .. ": demora a entrar")
		end
	end

	---------------------------------------------------------------- a taça da bandeja está grudada, e ele faz questão: ela nunca vira
	local jarbas = LOOK.People[4]
	for kind in KINDS do
		local clip = clipOf(jarbas, kind)
		for i = 0, 60 do
			local when = math.min(clip.Length * i / 60, clip.Length - 1e-5)
			local _, r = weapon(jarbas, at(jarbas, kind, when))
			t.check(r[5] > 0.9, ("%s%s em %.2f: a bandeja tomba (%.2f)"):format(jarbas.Id, kind, when, r[5]))
		end
	end

	---------------------------------------------------------------- a arma não atravessa a própria cabeça, e a outra mão encosta na testa sem entrar nela
	local function sunken(person: any, body: { [string]: CF }, p: V): number
		local c = point(body.Head, { 0, 3.4 * person.Scale[1] + 0.72 * person.Head, 0 })
		return 0.6 * person.Head - math.sqrt((p[1] - c[1]) ^ 2 + (p[2] - c[2]) ^ 2 + (p[3] - c[3]) ^ 2)
	end
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local inside, worst, sunk, last = 0, 0, 0, #WEAPONS[person.Id]
			for i = 0, 80 do
				local body = at(person, kind, math.min(clip.Length * i / 80, clip.Length - 1e-5))
				local list, most = weapon(person, body), 0
				-- (o meio do caminho entre o cabo e cada ponto também conta)
				for k = 1, last do
					for _, f in { 0.35, 0.7, 1 } do
						local a, b = list[1], list[k]
						most = math.max(most, sunken(person, body, { a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f }))
					end
				end
				inside += if most > 0.16 then 1 else 0
				worst = math.max(worst, most)
				sunk = math.max(sunk, sunken(person, body, point(body.LeftHand, palm(person, "Left"))))
			end
			t.check(inside <= (if clip.Looped then 0 else 4), ("%s%s: a arma entra %.2f na cabeça, em %d de 81 quadros"):format(person.Id, kind, worst, inside))
			t.check(sunk < 0.2, ("%s%s: a mão esquerda entra %.2f na cabeça"):format(person.Id, kind, sunk))
		end
	end

	---------------------------------------------------------------- o punho não dobra para trás: a manga passaria por cima da mão, e a arma pareceria colada nas costas dela
	for _, person in LOOK.People do
		for _, kind in { "Idle", "Walk", "Run", "Tired", "Gloat" } do
			local clip = clipOf(person, kind)
			for _, side in { "Right", "Left" } do
				local sum, worst = 0, 0
				for i = 0, 59 do
					local body = at(person, kind, clip.Length * i / 60)
					local fore, fist = body[side .. "LowerArm"].r, body[side .. "Hand"].r
					local bend = math.deg(math.acos(math.clamp(fore[2] * fist[2] + fore[5] * fist[5] + fore[8] * fist[8], -1, 1)))
					sum += bend / 60
					worst = math.max(worst, bend)
				end
				t.check(sum < 120 and worst < 134, ("%s%s: o punho (%s) dobra %.0f graus (em média, %.0f)"):format(person.Id, kind, side, worst, sum))
			end
		end
	end

	---------------------------------------------------------------- a saia da Duquesa é dura (vai no quadril): parada, andando e correndo, o joelho não pode furar o pano
	local duquesa = LOOK.People[6]
	local function pokes(body: { [string]: CF }): number
		local hip, worst = body.LowerTorso, 0
		for part, points in LEG do
			for _, side in { 1, -1 } do
				local limb = body[(if side == 1 then "Right" else "Left") .. part]
				for _, v in points do
					local w = point(limb, { side * v[1] * duquesa.Scale[2], v[2] * duquesa.Scale[1], v[3] * duquesa.Scale[2] })
					local d, r = { w[1] - hip.o[1], w[2] - hip.o[2], w[3] - hip.o[3] }, hip.r
					local x, y, z = r[1] * d[1] + r[4] * d[2] + r[7] * d[3], r[2] * d[1] + r[5] * d[2] + r[8] * d[3], r[3] * d[1] + r[6] * d[2] + r[9] * d[3]
					for i = 2, #SKIRT do
						local a, b = SKIRT[i - 1], SKIRT[i]
						if y >= a[1] and y <= b[1] then
							local k = (y - a[1]) / (b[1] - a[1])
							local wide, deep, middle = a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k, a[4] + (b[4] - a[4]) * k
							if z < middle then
								worst = math.max(worst, ((math.abs(x) / wide) ^ 2.1 + ((middle - z) / deep) ^ 2.1) ^ (1 / 2.1) - 1)
							end
						end
					end
				end
			end
		end
		return worst
	end
	for _, kind in { "Idle", "Walk", "Run", "Tired" } do
		local clip = clipOf(duquesa, kind)
		for i = 0, 80 do
			local when = math.min(clip.Length * i / 80, clip.Length - 1e-5)
			local out = pokes(at(duquesa, kind, when))
			t.check(out < 0.06, ("%s%s em %.2f: a perna fura a saia (%.0f%% para fora)"):format(duquesa.Id, kind, when, 100 * out))
		end
	end

	---------------------------------------------------------------- a queda: senta, fica tonto e o levantar emenda
	local function gap(a: any, b: any): (number, string)
		local most, where = 0, ""
		for joint in byName do
			local v, w = a[joint] or { 0, 0, 0 }, b[joint] or { 0, 0, 0 }
			local r1, r2 = turn(v[1], v[2], v[3]), turn(w[1], w[2], w[3])
			local trace = 0
			for k = 1, 9 do
				trace += r1[k] * r2[k]
			end
			local angle = math.deg(math.acos(math.clamp((trace - 1) / 2, -1, 1)))
			if angle > most then
				most, where = angle, joint
			end
		end
		return most, where
	end
	t.check(math.abs(EliteClips.FallTime - 0.7) < 1e-6, "o tombo dura 0,7 s")
	for _, person in LOOK.People do
		local id = person.Id
		local fall, up = clipOf(person, "Fall"), clipOf(person, "Up")
		t.check(fall.HoldFrom > EliteClips.FallTime and fall.HoldAt > fall.HoldFrom and fall.HoldAt <= fall.Length + 1e-6, id .. ": o Fall espera no tonto")
		local a, b = BodyClips.Sample(fall, fall.HoldFrom, {}), BodyClips.Sample(fall, fall.HoldAt - 1e-4, {})
		local far, joint = gap(BodyClips.Sample(fall, fall.Length - 1e-4, {}), BodyClips.Sample(up, 0, {}))
		t.check(far < 40, ("%s: do tonto para o levantar, %s pula %.0f graus"):format(id, joint, far))
		t.check(gap(a, b) > 4, id .. ": tonto parado")
		-- sentado: o quadril baixo; em pé no fim do Up
		local low, stood = at(person, "Fall", fall.HoldFrom + 0.3).LowerTorso, at(person, "Up", up.Length - 1e-4).LowerTorso
		t.check(point(low, { 0, 1.9 * person.Scale[1], 0 })[2] < 0.75 * person.Scale[1], id .. ": tonto em pé")
		t.check(point(stood, { 0, 1.9 * person.Scale[1], 0 })[2] > 1.7 * person.Scale[1], id .. ": o Up não levanta")
		-- quem manda em quem: a pancada por cima do golpe, o golpe por cima do andar, o andar por cima da mania
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Walk") and p("Walk") == p("Run") and p("Run") < p("SwingA") and p("SwingA") == p("SwingB") and p("SwingB") < p("Hit"), id .. ": a ordem dos clipes")
		t.check(p("Alert") > p("Run") and p("Alert") < p("Hit") and p("Tired") < p("Hit") and p("Fall") == p("Hit") and p("Up") == p("Hit"), id .. ": a ordem dos clipes")
	end

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local keys = if clip.Make then clip.Make() else clip.Keys
			for i = 2, #keys do
				local from, to = keys[i - 1].T, keys[i].T
				local walked: { [string]: number }, before, first = {}, nil :: any, nil :: any
				for step = 0, 8 do
					local now = table.clone(BodyClips.Sample(clip, math.min(from + (to - from) * step / 8, clip.Length - 1e-5), {}))
					for joint, v in before or {} do
						walked[joint] = (walked[joint] or 0) + (gap({ [joint] = v }, { [joint] = now[joint] }))
					end
					before = now
					first = first or now
				end
				for joint, sum in walked do
					local straight = gap({ [joint] = first[joint] }, { [joint] = before[joint] })
					t.check(sum < 1.35 * straight + 35, ("%s%s em %.2f: %s anda %.0f graus para chegar a %.0f"):format(person.Id, kind, from, joint, sum, straight))
				end
			end
		end
	end

	---------------------------------------------------------------- no mesmo trio, um não se mexe como o outro, e os dois golpes de cada um não são o mesmo
	local function differ(a: any, b: any): number
		local sum = 0
		for step = 0, 15 do
			sum += (gap(BodyClips.Sample(a, a.Length * step / 16, {}), BodyClips.Sample(b, b.Length * step / 16, {})))
		end
		return sum / 16
	end
	for _, team in TEAMS do
		for _, kind in OWN do
			for i = 1, 3 do
				for k = i + 1, 3 do
					local one, two = LOOK.People[team[i]], LOOK.People[team[k]]
					local far = differ(clipOf(one, kind), clipOf(two, kind))
					t.check(far > 35, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, far))
				end
			end
		end
	end
	for _, person in LOOK.People do
		t.check(differ(clipOf(person, "SwingA"), clipOf(person, "SwingB")) > 25, person.Id .. ": os dois golpes são o mesmo")
	end
end
