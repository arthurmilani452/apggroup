--[[
	Os três ladrões rivais (Config.RivalLook, Shared/RivalClips): todo jeito existe para os três, o laço emenda, ninguém patina nem afunda no chão, a mão não
	larga o nó do saco, a ponta do pé de cabra fica presa no portão e um não se mexe como o outro. Os modelos do Blender são conferidos no test_ladroes.py.
]]

-- tipo = { duração mínima, máxima, repete? }
local KINDS = {
	Jog = { 2, 4, true }, Sneak = { 2, 4, true }, Haul = { 1, 4, true }, Run = { 1, 4, true }, Grab = { 2.2, 2.6, true }, Pry = { 1.1, 1.3, true }, Hit = { 0.38, 0.46, false },
	Fall = { 1.5, 3, false }, Dizzy = { 0.7, 2, true }, Up = { 0.75, 0.85, false }, Angry = { 1.5, 1.7, false }, Laugh = { 2.1, 2.3, false }, Bitten = { 0.7, 0.9, true },
	Thrown = { 0.5, 0.7, true }, Rest = { 4, 6, true }, Scare = { 0.4, 0.5, false }, Rise = { 2.9, 3.1, false }, Dive = { 1.35, 1.45, false },
}
local SEWER = { Rise = 1, Dive = -1 } -- o bueiro: de que lado dele fica o buraco (o resto do teste do chão não vale: ele entra nele)
local STEPS = { "Jog", "Sneak", "Haul", "Run" }
local SPEEDS = { 16, 20, 30, 42, 54 } -- da primeira à última zona; a ponta do pé só vai até 20
local FORMS = { Ball = true, Block = true, Cylinder = true, Roll = true }
local STICK = { 0, 1.97, -0.7 } -- a ponta do gancho no PeDeCabra, a partir do cabo (a mão)

type V = { number }
type CF = { r: V, o: V }

-- giro x, depois y, depois z, como as juntas do BodyAnim (CFrame.Angles)
local function turn(x: number, y: number, z: number): V
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
end

local function degrees(v: V): V
	return turn(math.rad(v[1]), math.rad(v[2]), math.rad(v[3]))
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

local function apart(a: V, b: V): number
	return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local BodyClips = t.require("ReplicatedStorage/Shared/BodyClips")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local RivalClips = t.require("ReplicatedStorage/Shared/RivalClips")
	local LOOK = Config.RivalLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 3, "são três ladrões")
	for i, id in { "MaoLeve", "Fumaca", "Pantufa" } do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem dos três é contrato")
		t.eq(person.Model, "Lad" .. id, "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Bag.Model == "Saco" .. id and Config.Models[person.Bag.Model] ~= nil and not ModelNames.ServerOnly(person.Bag.Model), "o saco de " .. id)
		t.check(Config.Models[person.Tool.Model] ~= nil and person.Gate > 1 and person.Gate < 4, "o pé de cabra de " .. id)
		for _, row in { person.Bag, person.Bag.Empty, person.Tool } do
			t.check(#row.At == 3 and #row.Turn == 3, id .. ": falta o lugar ou o giro do que ele leva")
		end
		t.check(PedRig.Limb(person.Bag.Empty.Limb .. "Saco") ~= nil and person.Bag.Empty.Scale > 0.3 and person.Bag.Empty.Scale < 0.8, id .. ": o saco vazio")
		t.check(person.Bag.Floor[1] > 0.9 and person.Bag.Floor[2] > 1.4, id .. ": o saco do chão fica do lado direito dele, em pé")
		-- a mesma reserva em peças do povo da rua, e o corpo inteiro vestido
		local main, limbs = {}, 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(not main[piece.limb] and piece.color ~= nil, id .. ": " .. piece.limb .. " repetido ou sem cor")
				main[piece.limb] = true
				limbs += 1
			end
		end
		t.eq(limbs, 15, id .. ": as 15 peças do corpo")
		t.check(#person.Extras >= 2 and #person.Extras <= 6, id .. ": reserva vazia ou pesada")
		for _, row in person.Extras do
			local limb, rest = PedRig.Limb(row[1])
			t.check(limb ~= nil and rest ~= "" and FORMS[row[2]] and #row[3] == 3 and #row[4] == 3 and #row[5] == 3 and (row[6] == nil or #row[6] == 3), id .. ": peça " .. row[1])
		end
	end
	local tall, wide = LOOK.People[1], LOOK.People[2]
	t.check(tall.Scale[1] / wide.Scale[1] > 1.5, "o comprido e a baixinha têm quase a mesma altura")

	---------------------------------------------------------------- as contas do corpo
	RivalClips.Register(BodyClips.Clips, LOOK)
	for _, clip in BodyClips.Clips do
		if clip.Cook then
			t.require("ReplicatedStorage/Shared/ClipRig").Warm(clip) -- (no jogo quem faz as contas é o ClipCook)
		end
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
		return BodyClips.Clips[RivalClips.Name(person.Id, kind)]
	end
	local function at(person: any, kind: string, seconds: number): { [string]: CF }
		return solve(person, BodyClips.Sample(clipOf(person, kind), seconds, {}))
	end
	-- a sola de um pé: a altura do ponto mais baixo dela, e onde está a ponta do pé ao longo do caminho (z)
	local function sole(person: any, body: { [string]: CF }, side: string): (number, number)
		local k, wide_ = if side == "Right" then 1 else -1, person.Scale[2]
		local low = math.huge
		for _, x in { 0.2, 0.39, 0.58 } do
			for _, d in { -0.66, -0.4, 0, 0.36 } do
				low = math.min(low, point(body[side .. "Foot"], { x * k * wide_, 0, d * wide_ })[2])
			end
		end
		return low, point(body[side .. "Foot"], { 0.39 * k * wide_, 0, -0.66 * wide_ })[3]
	end
	-- o meio da mão no boneco em pé: onde ela segura o nó e o cabo
	local function palm(person: any, side: string): V
		local grip = person.Bag.At
		return { (if side == "Right" then 1 else -1) * grip[1] * person.Scale[2], grip[2] * person.Scale[1], grip[3] * person.Scale[2] }
	end

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind in RivalClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	for _, person in LOOK.People do
		for kind, rule in KINDS do
			local name = RivalClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.check(RivalClips.Kinds[kind] and clip ~= nil, "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] and clip.Length <= rule[2], ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			if SEWER[kind] then
				continue
			end
			local lowest, hips, palms = math.huge, math.huge, math.huge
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
			end
			t.check(lowest > -0.07, ("%s: a sola entra %.2f no chão"):format(name, -lowest))
			-- (voando ou com o cachorro na calça, não encosta; sentada na poltrona, a perna curta da Fumaça também não)
			t.check(lowest < (if kind == "Thrown" or kind == "Bitten" then 1.6 elseif kind == "Rest" then 0.6 else 0.12), ("%s: nunca encosta no chão (%.2f)"):format(name, lowest))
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
	end

	---------------------------------------------------------------- o bueiro: só passa do chão dentro do buraco, começa (ou acaba) escondido, cai em pé no lugar certo, e a tampa sai da frente
	local W = Config.Rivals.Way
	t.eq(RivalClips.Hole, W.Hole, "o buraco fica onde a rota diz")
	for _, person in LOOK.People do
		local up, side = person.Scale[1], person.Scale[2]
		for kind, k in SEWER do
			local clip = clipOf(person, kind)
			t.check(math.abs(clip.Length - Config.Rivals.Arrive[kind]) < 1e-6, person.Id .. kind .. ": o servidor espera outro tanto")
			local function points(when: number): { V }
				local body = at(person, kind, math.min(when, clip.Length - 1e-5))
				local list = { point(body.Head, { 0, 3.4 * up + 0.65, 0 }), point(body.UpperTorso, { 0, 2.8 * up, 0 }), point(body.LowerTorso, { 0, 1.8 * up, 0 }) }
				for name, s in { Right = 1, Left = -1 } do
					table.insert(list, point(body[name .. "Hand"], palm(person, name)))
					table.insert(list, point(body[name .. "LowerArm"], { 0.95 * side * s, 2.45 * up, 0 }))
					table.insert(list, point(body[name .. "LowerLeg"], { 0.38 * side * s, 1.1 * up, 0 }))
					for _, d in { -0.66, 0.3 } do
						table.insert(list, point(body[name .. "Foot"], { 0.39 * side * s, 0, d * side }))
					end
				end
				return list
			end
			local worst, where = 0, ""
			for i = 0, 150 do
				local when = clip.Length * i / 150
				local lid = RivalClips.Lid(person.Id, kind, i / 150)
				local through = false
				for _, p in points(when) do
					local far = math.sqrt(p[1] ^ 2 + (p[3] - k * W.Hole) ^ 2)
					if p[2] < -0.12 and far > worst then
						worst, where = far, ("%.2f s"):format(when)
					end
					through = through or (math.abs(p[2]) < 0.35 and far < 1.1)
				end
				t.check(not through or lid[2] > 0.3 or math.abs(lid[1]) > 2, ("%s%s em %.2f: passa por dentro da tampa"):format(person.Id, kind, when))
				t.check(lid[2] > -0.02, person.Id .. kind .. ": a tampa entra no chão")
			end
			t.check(worst < 1.45, ("%s%s: atravessa a rua a %.2f do meio do buraco (%s)"):format(person.Id, kind, worst, where))
			local hidden, stood = if k == 1 then points(0) else points(clip.Length), if k == 1 then points(clip.Length) else points(0)
			for _, p in hidden do
				t.check(p[2] < -0.3, person.Id .. kind .. ": dá para ver ele quando devia estar lá embaixo")
			end
			t.check(hidden[1][2] < -2.3, person.Id .. kind .. ": o chapéu fica de fora")
			t.check(math.abs(stood[3][1]) < 0.2 and math.abs(stood[3][3]) < 0.35, person.Id .. kind .. ": em pé fora do lugar")
			local lowest = math.min(sole(person, at(person, kind, if k == 1 then clip.Length - 1e-5 else 0), "Right"), (sole(person, at(person, kind, if k == 1 then clip.Length - 1e-5 else 0), "Left")))
			t.check(lowest > -0.07 and lowest < 0.12, ("%s%s: em pé a %.2f do chão"):format(person.Id, kind, lowest))
			for _, u in { 0, 1 } do
				local lid = RivalClips.Lid(person.Id, kind, u)
				for n, v in lid do
					t.check(math.abs(if n > 3 then (v + 180) % 360 - 180 else v) < 0.05, ("%s%s: a tampa fora do lugar no %s (%d: %.2f)"):format(person.Id, kind, if u == 0 then "começo" else "fim", n, v))
				end
			end
		end
		t.eq(clipOf(person, "Rise").In, 0, "já começa lá embaixo")
		t.eq(clipOf(person, "Dive").Out, 0, "e acaba lá embaixo")
		t.eq(clipOf(person, "Dive").HoldAt, clipOf(person, "Dive").Length, "onde espera")
	end
	t.eq(#RivalClips.Lid("Ninguem", "Rise", 0.5), 6, "quem não existe não mexe na tampa")

	---------------------------------------------------------------- o pé não patina, de 16 a 54 studs por segundo
	for _, person in LOOK.People do
		for _, kind in STEPS do
			local clip = clipOf(person, kind)
			local steady = RivalClips.Rate(person, kind, 20) / 20
			for _, speed in SPEEDS do
				local rate = RivalClips.Rate(person, kind, speed)
				t.check(math.abs(rate / speed - steady) < 1e-6, ("%s%s: a %d studs/s o passo não acompanha"):format(person.Id, kind, speed))
				t.check(rate > 0.5 and (rate < 9 or kind == "Sneak" and speed > 20), ("%s%s: %.1f passadas por segundo"):format(person.Id, kind, rate))
			end
			-- quanto a sola escorrega: enquanto está no chão, a ponta do pé anda para trás na velocidade em que o corpo vai para a frente
			local rate, speed, duty = RivalClips.Rate(person, kind, 30), 30, RivalClips.Styles[person.Id][kind].Duty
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
				t.check(air > 0.15 * person.Scale[1], ("%s%s: o pé %s arrasta (%.2f)"):format(person.Id, kind, side, air))
			end
		end
		t.eq(RivalClips.Rate(person, "Grab", 30), 1, "o que não anda tem o tempo dele")
	end

	---------------------------------------------------------------- a mão segura o nó e o saco pende nas costas
	for _, person in LOOK.People do
		local up, side = person.Scale[1], person.Scale[2]
		local bag, high = person.Bag, person.Bag.Floor[2]
		local grip = palm(person, "Right")
		t.check(apart(grip, { 0.97 * side, 1.92 * up, 0 }) < 0.55 * up, person.Id .. ": o nó fica longe do punho")
		for _, kind in { "Haul", "Hit" } do
			local clip = clipOf(person, kind)
			for i = 0, 40 do
				local body = at(person, kind, math.min(clip.Length * i / 40, clip.Length - 1e-5))
				local r = mul(body.RightHand.r, degrees(bag.Turn))
				local knot = point(body.RightHand, grip)
				local shoulder = point(body.UpperTorso, { 0.8 * side, 3.12 * up, 0 })
				local belly = rotate(r, { 0, -0.6 * high, 0.45 * high }) -- a barriga do saco, a partir do nó
				local where = ("%s%s em %.2f"):format(person.Id, kind, clip.Length * i / 40)
				t.check(r[5] > 0.8, where .. ": o saco tomba (" .. ("%.2f"):format(r[5]) .. ")")
				t.check(apart(knot, shoulder) < 1.05 * up, where .. ": o nó sai do ombro")
				t.check(knot[3] + belly[3] > shoulder[3] + 0.3, where .. ": o saco não está nas costas")
				t.check(knot[2] + belly[2] - 0.4 * high > 0.12, where .. ": o saco arrasta no chão")
			end
		end
		-- no balcão e na gargalhada as mãos trabalham em cima do saco em pé e do balcão, nunca dentro dele
		t.check(math.abs(bag.Floor[1]) > 0.6 * side + 0.4, person.Id .. ": o saco do chão em cima do pé dele")
	end

	---------------------------------------------------------------- o pé de cabra não sai do vão do portão
	for _, person in LOOK.People do
		local tool, clip = person.Tool, clipOf(person, "Pry")
		local first: V?, far, reach = nil, 0, 0
		for i = 0, 60 do
			local body = at(person, "Pry", math.min(clip.Length * i / 60, clip.Length - 1e-5))
			local held = rotate(mul(body.RightHand.r, degrees(tool.Turn)), STICK)
			local hand = point(body.RightHand, { tool.At[1] * person.Scale[2], tool.At[2] * person.Scale[1], tool.At[3] * person.Scale[2] })
			local tip = { hand[1] + held[1], hand[2] + held[2], hand[3] + held[3] }
			first = first or tip
			far = math.max(far, apart(tip, first :: V))
			reach = math.max(reach, math.abs(-tip[3] - person.Gate))
			-- a mão esquerda também está na barra
			local other = point(body.LeftHand, palm(person, "Left"))
			local along = rotate(mul(body.RightHand.r, degrees(tool.Turn)), { 0, 1, 0 })
			local to = { other[1] - hand[1], other[2] - hand[2], other[3] - hand[3] }
			local on = to[1] * along[1] + to[2] * along[2] + to[3] * along[3]
			local off = math.sqrt(math.max(0, to[1] ^ 2 + to[2] ^ 2 + to[3] ^ 2 - on ^ 2))
			t.check(off < 0.75 and on > 0 and on < 1.6, ("%s: no portão, a outra mão larga a barra (%.2f, %.2f)"):format(person.Id, on, off))
		end
		t.check(far < 0.3, ("%s: a ponta do pé de cabra anda %.2f no portão"):format(person.Id, far))
		t.check(reach < 0.6, ("%s: a ponta do pé de cabra fica a %.2f do portão"):format(person.Id, reach))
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
	for _, person in LOOK.People do
		local id = person.Id
		local fall, up, dizzy = clipOf(person, "Fall"), clipOf(person, "Up"), clipOf(person, "Dizzy")
		t.check(fall.HoldFrom > RivalClips.FallTime and fall.HoldAt > fall.HoldFrom and fall.HoldAt <= fall.Length + 1e-6, id .. ": o Fall espera no tonto")
		t.check(math.abs(RivalClips.FallTime - 0.7) < 1e-6, "o tombo dura 0,7 s")
		local a, b = BodyClips.Sample(fall, fall.HoldFrom, {}), BodyClips.Sample(fall, fall.HoldAt - 1e-4, {})
		local far, joint = gap(BodyClips.Sample(fall, fall.Length - 1e-4, {}), BodyClips.Sample(up, 0, {}))
		t.check(far < 40, ("%s: do tonto para o levantar, %s pula %.0f graus"):format(id, joint, far))
		t.check(gap(a, b) > 4, id .. ": tonto parado")
		-- sentado: o quadril baixo; em pé no fim do Up
		local low = at(person, "Dizzy", dizzy.Length * 0.4).LowerTorso
		local stood = at(person, "Up", up.Length - 1e-4).LowerTorso
		t.check(point(low, { 0, 1.9 * person.Scale[1], 0 })[2] < 0.75 * person.Scale[1], id .. ": tonto em pé")
		t.check(point(stood, { 0, 1.9 * person.Scale[1], 0 })[2] > 1.7 * person.Scale[1], id .. ": o Up não levanta")
		-- quem manda em quem: a pancada por cima do que ele fazia, e o canto por baixo de tudo
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Rest") < p("Jog") and p("Jog") < p("Grab") and p("Grab") < p("Hit") and p("Haul") < p("Scare") and p("Haul") < p("Laugh"), id .. ": a ordem dos clipes")
	end

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			for i = 2, #clip.Keys do
				local from, to = clip.Keys[i - 1].T, clip.Keys[i].T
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

	---------------------------------------------------------------- um não se mexe como o outro
	for kind in KINDS do
		for i = 1, 3 do
			for k = i + 1, 3 do
				local one, two = LOOK.People[i], LOOK.People[k]
				local a, b = clipOf(one, kind), clipOf(two, kind)
				local sum = 0
				for step = 0, 15 do
					local x, y = BodyClips.Sample(a, a.Length * step / 16, {}), BodyClips.Sample(b, b.Length * step / 16, {})
					sum += (gap(x, y))
				end
				t.check(sum / 16 > 35, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, sum / 16))
			end
		end
	end
end
