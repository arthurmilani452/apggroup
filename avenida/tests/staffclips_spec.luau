--[[
	As pessoas que tomam conta das lojas perto da praça (Config.StaffLook, Shared/StaffClips): todo jeito existe para cada uma, o laço emenda, ninguém patina nem
	afunda no chão, a arma chega na frente em até 0,1 s no golpe, a queda e o levantar emendam, e uma não se mexe como a outra. Os modelos do Blender são
	conferidos no test_segurancas_loja.py.
]]

-- tipo = { duração mínima, máxima, repete? } (no Walk e no Run, a de uma passada)
local KINDS = {
	Idle = { 4, 6, true }, Walk = { 1, 4, true }, Run = { 1, 4, true }, Alert = { 0.5, 0.6, false }, SwingA = { 0.45, 0.55, false }, SwingB = { 0.45, 0.55, false },
	Hit = { 0.3, 0.4, false }, Fall = { 1.5, 3, false }, Up = { 0.85, 0.95, false }, Tired = { 0.9, 1.4, true }, Gloat = { 1.5, 1.7, false },
	Panic = { 1.2, 1.6, true }, Shout = { 1.05, 1.15, false }, Arrive = { 0.85, 0.95, false },
}
local ALL = { "Idle", "Walk", "Run", "Alert", "Hit", "Fall", "Up" } -- os que todo mundo tem
local FIGHT = { "SwingA", "SwingB", "Tired", "Gloat" } -- quem bate
-- quem é quem, na ordem da ficha, e o que só ela tem
local WHO = {
	{ Id = "Pasteleiro", Kind = "Pasteleiro", Own = { "Panic", "Shout" }, Harmless = true },
	{ Id = "SalvaVidas", Kind = "SalvaVidas", Own = {} },
	{ Id = "Posto1", Kind = "Posto", Own = {} },
	{ Id = "Posto2", Kind = "Posto", Own = {} },
	{ Id = "Plantao", Kind = "Extra", Own = { "Arrive" } },
}
local SPEEDS = { Walk = { 5, 8, 12 }, Run = { 12, 19.5, 27, 31.5, 46 } }

type V = { number }
type CF = { r: V, o: V }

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
	local ClipRig = t.require("ReplicatedStorage/Shared/ClipRig")
	local StaffClips = t.require("ReplicatedStorage/Shared/StaffClips")
	local LOOK = Config.StaffLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, #WHO, "quantas pessoas")
	for i, row in WHO do
		local person = LOOK.People[i]
		local id = row.Id
		t.eq(person.Id, id, "a ordem é contrato")
		t.eq(person.Kind, row.Kind, id .. ": o tipo no Config.Guards")
		t.check(person.Kind == "Extra" or Config.Guards[person.Kind] ~= nil, id .. ": tipo que não existe no Config.Guards")
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(#person.Tool.At == 3 and #person.Tool.Turn == 3, id .. ": falta o lugar ou o giro da arma")
		if not row.Harmless then
			t.check(person.Swing ~= nil and Config.Sounds[person.Swing.Sound] ~= nil and person.Swing.Volume > 0 and person.Swing.Speed > 0, id .. ": o som do golpe não existe")
		end
		local main, limbs = {}, 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(not main[piece.limb] and piece.color ~= nil, id .. ": " .. piece.limb .. " repetido ou sem cor")
				main[piece.limb] = true
				limbs += 1
			end
		end
		t.eq(limbs, 15, id .. ": as 15 peças do corpo")
	end

	---------------------------------------------------------------- as contas do corpo
	StaffClips.Register(BodyClips.Clips, LOOK)
	do -- com pause: todos já valem na primeira pausa, e no fim nenhum tem conta por fazer
		local clips: { [string]: any }, rests, whole = {}, 0, 0
		StaffClips.Register(clips, LOOK, function()
			rests += 1
			if rests == 1 then
				for _ in clips do
					whole += 1
				end
			end
		end)
		local n = 0
		for name, clip in clips do
			n += 1
			t.check(clip.Make == nil and #clip.Keys > 5, name .. ": as contas ficaram pela metade")
		end
		t.check(n > 0 and whole == n and rests > 10 * n, "o Register com pause")
	end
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
		return BodyClips.Clips[StaffClips.Name(person.Id, kind)]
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
	local function palm(person: any, side: string): V
		local grip = person.Tool.At
		return { (if side == "Right" then 1 else -1) * grip[1] * person.Scale[2], grip[2] * person.Scale[1], grip[3] * person.Scale[2] }
	end

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind in StaffClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	local function kindsOf(row: any): { string }
		local list = table.clone(ALL)
		table.move(row.Own, 1, #row.Own, #list + 1, list)
		if not row.Harmless then
			table.move(FIGHT, 1, #FIGHT, #list + 1, list)
		end
		return list
	end
	for i, row in WHO do
		local person = LOOK.People[i]
		local has = {}
		for _, kind in kindsOf(row) do
			has[kind] = true
			local rule = KINDS[kind]
			local name = StaffClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.check(StaffClips.Has(person.Id, kind) and clip ~= nil, "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] and clip.Length <= rule[2], ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped == true, rule[3], name .. ": repete?")
			local lowest, hips, palms, highest = math.huge, math.huge, math.huge, -math.huge
			for k = 0, 80 do
				local when = math.min(clip.Length * k / 80, clip.Length - 1e-5)
				local pose = BodyClips.Sample(clip, when, {})
				for joint, v in pose do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for _, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
					end
				end
				local body = solve(person, pose)
				local both = math.huge
				for _, side in { "Right", "Left" } do
					local low = sole(person, body, side)
					lowest, both = math.min(lowest, low), math.min(both, low)
					palms = math.min(palms, point(body[side .. "Hand"], palm(person, side))[2])
				end
				highest = math.max(highest, both)
				hips = math.min(hips, point(body.LowerTorso, { 0, 1.62 * person.Scale[1], 0.2 * person.Scale[2] })[2])
			end
			t.check(lowest > -0.07, ("%s: a sola entra %.2f no chão"):format(name, -lowest))
			t.check(lowest < 0.12, ("%s: nunca encosta no chão (%.2f)"):format(name, lowest))
			t.check(highest < 1.5, ("%s: voa (%.2f)"):format(name, highest))
			t.check(hips > 0, ("%s: o traseiro entra no chão (%.2f)"):format(name, hips))
			t.check(palms > 0.12, ("%s: a mão entra no chão (%.2f)"):format(name, palms))
			if clip.Looped then
				local a, b = BodyClips.Sample(clip, 0, {}), BodyClips.Sample(clip, clip.Length - 1e-4, {})
				for joint, v in a do
					for k, n in v do
						t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
					end
				end
			end
		end
		for kind in StaffClips.Kinds do
			t.eq(StaffClips.Has(person.Id, kind), has[kind] == true, ("%s: %s fora da lista dele"):format(person.Id, kind))
			t.eq(clipOf(person, kind) ~= nil, has[kind] == true, StaffClips.Name(person.Id, kind))
		end
	end
	t.eq(StaffClips.Has("Ninguem", "Idle"), false, "quem não existe não tem clipe")

	---------------------------------------------------------------- o pé não patina, na velocidade de cada um
	for _, person in LOOK.People do
		for kind, speeds in SPEEDS do
			local clip = clipOf(person, kind)
			local steady = StaffClips.Rate(person, kind, speeds[2]) / speeds[2]
			for _, speed in speeds do
				local rate = StaffClips.Rate(person, kind, speed)
				t.check(math.abs(rate / speed - steady) < 1e-6, ("%s%s: a %g studs/s o passo não acompanha"):format(person.Id, kind, speed))
				t.check(rate > 0.5 and rate < 9, ("%s%s: %.1f passadas por segundo a %g studs/s"):format(person.Id, kind, rate, speed))
			end
			-- quanto a sola escorrega: enquanto está no chão, a ponta do pé anda para trás na velocidade em que o corpo vai para a frente
			local speed = speeds[2]
			local rate, duty = StaffClips.Rate(person, kind, speed), StaffClips.Styles[person.Id][kind].Duty
			for _, side in { "Right", "Left" } do
				local worst, high, air = 0, 0, 0
				for step = 0, clip.Length - 1 do
					local start = step + (if side == "Right" then 0 else 0.5)
					local from = 0
					for k = 0, 24 do
						local low, z = sole(person, at(person, kind, (start + duty * k / 24) % clip.Length), side)
						from = if k == 0 then z else from
						worst = math.max(worst, math.abs(z - from - speed * duty * k / 24 / rate))
						high = math.max(high, low)
					end
					air = math.max(air, (sole(person, at(person, kind, (start + (1 + duty) / 2) % clip.Length), side)))
				end
				t.check(worst < 0.12, ("%s%s: o pé %s escorrega %.2f studs"):format(person.Id, kind, side, worst))
				t.check(high < 0.12, ("%s%s: o pé %s sai %.2f do chão na hora de pisar"):format(person.Id, kind, side, high))
				t.check(air > (if kind == "Run" then 0.15 else 0.05) * person.Scale[1], ("%s%s: o pé %s arrasta (%.2f)"):format(person.Id, kind, side, air))
			end
		end
		t.eq(StaffClips.Rate(person, "Idle", 30), 1, "o que não anda tem o tempo dele")
	end

	---------------------------------------------------------------- o golpe: a mão da arma chega na frente dele em até 0,1 s, e os dois golpes são diferentes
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
	for i, row in WHO do
		local person = LOOK.People[i]
		if row.Harmless then
			t.check(not StaffClips.Has(person.Id, "SwingA"), row.Id .. " não bate em ninguém")
			continue
		end
		for _, kind in { "SwingA", "SwingB" } do
			local clip = clipOf(person, kind)
			local front, when = 0, 0
			for k = 0, 20 do
				local body = at(person, kind, 0.1 * k / 20)
				-- a ponta da arma: um palmo e meio na frente do cabo, no quadro dela
				local reach = -(point(body.RightHand, palm(person, "Right"))[3] + rotate(mul(body.RightHand.r, turn(math.rad(person.Tool.Turn[1]), math.rad(person.Tool.Turn[2]), math.rad(person.Tool.Turn[3]))), { 0, 1.5, 0 })[3])
				if reach > front then
					front, when = reach, 0.1 * k / 20
				end
			end
			t.check(front > 1.6, ("%s%s: em 0,1 s a arma só chega a %.2f na frente"):format(person.Id, kind, front))
			t.check(clip.In <= 0.05 and when <= 0.1, person.Id .. kind .. ": a entrada come o golpe")
		end
		local sum, a, b = 0, clipOf(person, "SwingA"), clipOf(person, "SwingB")
		for k = 0, 10 do
			sum += (gap(BodyClips.Sample(a, 0.3 * k / 10, {}), BodyClips.Sample(b, 0.3 * k / 10, {})))
		end
		t.check(sum / 11 > 35, ("%s: os dois golpes são quase o mesmo (%.0f graus)"):format(person.Id, sum / 11))
	end

	---------------------------------------------------------------- a queda: senta, fica tonto e o levantar emenda
	for _, person in LOOK.People do
		local id = person.Id
		local fall, up = clipOf(person, "Fall"), clipOf(person, "Up")
		t.check(fall.HoldFrom > 0.7 and fall.HoldAt > fall.HoldFrom and fall.HoldAt <= fall.Length + 1e-6, id .. ": o Fall espera no tonto")
		local a, b = BodyClips.Sample(fall, fall.HoldFrom, {}), BodyClips.Sample(fall, fall.HoldAt - 1e-4, {})
		local far, joint = gap(BodyClips.Sample(fall, fall.Length - 1e-4, {}), BodyClips.Sample(up, 0, {}))
		t.check(far < 40, ("%s: do tonto para o levantar, %s pula %.0f graus"):format(id, joint, far))
		t.check(gap(a, b) > 4, id .. ": tonto parado")
		-- sentado: o quadril baixo; em pé no fim do Up
		local low = at(person, "Fall", 0.7 + 1.6 * 0.5).LowerTorso
		local stood = at(person, "Up", up.Length - 1e-4).LowerTorso
		t.check(point(low, { 0, 1.9 * person.Scale[1], 0 })[2] < 0.75 * person.Scale[1], id .. ": tonto em pé")
		t.check(point(stood, { 0, 1.9 * person.Scale[1], 0 })[2] > 1.7 * person.Scale[1], id .. ": o Up não levanta")
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Walk") and p("Walk") == p("Run") and p("Run") < p("Alert") and p("Alert") < p("Hit") and p("Hit") == p("Fall"), id .. ": a ordem dos clipes")
	end

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for i, row in WHO do
		local person = LOOK.People[i]
		for _, kind in kindsOf(row) do
			local clip = clipOf(person, kind)
			ClipRig.Warm(clip)
			for k = 2, #clip.Keys do
				local from, to = clip.Keys[k - 1].T, clip.Keys[k].T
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

	---------------------------------------------------------------- o susto do Seu Pastel: a mão na cabeça, os dois lados e o chapéu no ar
	do
		local person = LOOK.People[1]
		local clip = clipOf(person, "Panic")
		local left, right, up, top, near = 0, 0, 0, 0, math.huge
		for k = 0, 160 do
			local u = k / 160
			local body = at(person, "Panic", math.min(clip.Length * u, clip.Length - 1e-5))
			local face = rotate(body.Head.r, { 0, 0, -1 })
			left, right = math.max(left, -face[1]), math.max(right, face[1])
			top = math.max(top, point(body.RightHand, palm(person, "Right"))[2])
			local mine = point(body.LeftHand, palm(person, "Left"))
			local ear = point(body.Head, { -0.7 * person.Head, 3.4 * person.Scale[1] + 0.8, 0 })
			near = math.min(near, math.sqrt((mine[1] - ear[1]) ^ 2 + (mine[2] - ear[2]) ^ 2 + (mine[3] - ear[3]) ^ 2))
			up = math.max(up, (StaffClips.Hat(person.Id, "Panic", u)))
			t.check(StaffClips.Hat(person.Id, "Panic", u) >= 0, "o chapéu entra na cabeça")
		end
		t.check(left > 0.5 and right > 0.5, ("grita para os dois lados (%.2f, %.2f)"):format(left, right))
		t.check(near < 0.75, ("a mão não chega na cabeça (%.2f)"):format(near))
		t.check(top > 3.4 * person.Scale[1] + 0.6, "os braços vão para o céu")
		t.check(up > 0.4 and up < 1, "o chapéu pula")
		t.eq((StaffClips.Hat(person.Id, "Walk", 0.3)), 0, "andando ele fica quieto")
	end

	---------------------------------------------------------------- uma não se mexe como a outra
	for kind in KINDS do
		for i = 1, #WHO do
			for k = i + 1, #WHO do
				local one, two = LOOK.People[i], LOOK.People[k]
				local a, b = clipOf(one, kind), clipOf(two, kind)
				if not (a and b) then
					continue
				end
				local sum = 0
				for step = 0, 15 do
					local x, y = BodyClips.Sample(a, a.Length * step / 16, {}), BodyClips.Sample(b, b.Length * step / 16, {})
					sum += (gap(x, y))
				end
				t.check(sum / 16 > 30, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, sum / 16))
			end
		end
	end
end
