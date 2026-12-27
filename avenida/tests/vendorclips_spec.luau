--[[
	Os quatro atendentes das lojas grandes (Config.VendorLook, Shared/VendorClips): todo jeito existe para os quatro, o laço emenda, o pé não sai do lugar, no assalto a cabeça
	some atrás do balcão e só o olho espia (o Monsieur Quilate, que não tem balcão, se encolhe de cócoras debaixo da bandeja), o punho não dobra para trás, o que vai na
	mão não entra na cabeça, e um não se mexe como o outro.
	Os modelos do Blender são conferidos no test_atendentes_barraca.py.
]]

-- tipo = { duração mínima, máxima, repete?, quadros no máximo }
local KINDS = {
	Idle = { 6, 8, true, 90 }, Greet = { 1.2, 1.6, false, 30 }, Scare = { 0.5, 0.5, false, 30 }, Hide = { 0.8, 1.2, true, 30 }, Peek = { 2.2, 2.2, false, 30 },
	Rise = { 0.9, 0.9, false, 30 },
}

type V = { number }
type CF = { r: V, o: V }

-- quem é de cada loja; Top = até onde o balcão tapa, do chão da loja; Crown = quanto do alto da cabeça ainda passa dele no Hide (a fruteira da Dona Nalva: a piada
-- dela é que só o chapéu fica de fora); Things = os pontos do que ele segura, a partir da palma e em pé (como no AtendentesBarraca.py),
-- na ordem do VendorClips.Things. Label = a peça tem hora marcada (Props) e só conta quando está à vista; Of = vai junto da coisa desse número;
-- Eaten = nesse clipe ela entra na boca de propósito, e não conta
local WHO: { [string]: any } = {
	Quiosque = {
		Model = "VenQuiosque", Top = 4.67, Crown = 0.9,
		Things = {
			{ { -0.66, 0.38, 0 }, { -0.05, 0.3, 0 }, { -1.27, 0.3, 0 }, { -0.66, 0.3, 0.6 }, { -0.66, 0.3, -0.6 }, { -0.66, 0.95, 0 }, { -0.66, -0.32, 0 } }, -- o coco
			{ { 0, 0.4, 0 }, { 0, 0.98, 0 }, { 0, 1.92, 0 }, { 0.98, 1.0, 0 }, { -0.98, 1.0, 0 }, { 0.7, 0.3, 0 }, { -0.7, 0.3, 0 } }, -- o abano
		},
	},
	Posto = { Model = "VenPosto", Top = 6.95, Things = {} },
	Eletronicos = {
		Model = "VenEletronicos", Top = 6.22,
		Things = { -- os dois celulares: o meio, os cantos, a tela, a ponta do dedo e, por último, a câmera
			{ { 0, 0.36, -0.33 }, { 0.36, 0.9, -0.33 }, { -0.36, 0.9, -0.33 }, { 0.36, -0.18, -0.33 }, { -0.36, -0.18, -0.33 }, { 0, 0.36, -0.42 }, { -0.15, 1.1, -0.12 }, { 0.13, 0.74, -0.19 } },
			{ { 0, 0.36, -0.33 }, { 0.36, 0.9, -0.33 }, { -0.36, 0.9, -0.33 }, { 0.36, -0.18, -0.33 }, { -0.36, -0.18, -0.33 }, { 0, 0.36, -0.42 }, { 0.15, 1.1, -0.12 }, { -0.13, 0.74, -0.19 } },
		},
		Hair = { { -0.28, 2.15, -0.4 }, { 0.22, 2.25, -0.75 }, { 0.72, 1.85, -1.2 }, { 1.2, 1.6, -0.9 }, { -0.5, 1.55, -0.8 }, { 0.45, 1.35, -1.6 }, { 0.6, 1.75, -0.4 } }, -- o topete, em partes da meia cabeça
	},
	Joalheria = { -- no chão, na frente do balcão: sem Top, o que vale é quanto ele encolhe (Crown = o alto da cabeça, já debaixo da bandeja)
		Model = "VenJoalheria", Crown = 0.85,
		Things = {
			{ Label = "HandLBandeja", { 0.25, 0.3, 0 }, { 1.6, 0.38, 0 }, { -1.1, 0.38, 0 }, { 0.25, 0.38, 1.35 }, { 0.25, 0.38, -1.35 }, { 1.2, 0.38, 0.95 }, { 1.2, 0.38, -0.95 }, { -0.7, 0.38, 0.95 }, { -0.7, 0.38, -0.95 } },
			{ Label = "HandLTampa", { 1.35, 0.22, 0 }, { 0.6, 0.24, 0 }, { 2.1, 0.24, 0 }, { 1.35, 0.24, 0.75 }, { 1.35, 0.24, -0.75 }, { 2.7, 0.14, 0 }, { 1.35, 0.14, 1.35 }, { 1.35, 0.14, -1.35 }, { 2.3, 0.14, 0.95 }, { 2.3, 0.14, -0.95 } },
			-- o diamante, em cima da bandeja: a mesa, a cintura e a ponta
			{ Of = 1, Label = "HandLDiamante", Eaten = "Scare", { 0.25, 1.7, 0 }, { 0.79, 1.7, 0 }, { -0.29, 1.7, 0 }, { 0.25, 1.7, 0.54 }, { 0.25, 1.7, -0.54 }, { 1.17, 1.26, 0 }, { -0.67, 1.26, 0 }, { 0.25, 1.26, 0.92 }, { 0.25, 1.26, -0.92 }, { 0.25, 0.42, 0 } },
		},
	},
}
local ORDER = { "Quiosque", "Posto", "Eletronicos", "Joalheria" }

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
	local VendorClips = t.require("ReplicatedStorage/Shared/VendorClips")
	local LOOK = Config.VendorLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName, limbs = {}, {}
	for _, j in joints do
		byName[j.name] = j
		limbs[j.child] = true
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, #ORDER, "quantos atendentes")
	for i, id in ORDER do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem é a das lojas")
		t.eq(person.Kind, id, id .. ": a loja dele")
		t.eq(person.Model, WHO[id].Model, "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Scale[1] >= 1.3 and person.Scale[1] <= 1.6 and person.Scale[2] >= 1.1 and person.Scale[2] <= 1.6 and person.Head >= 1.2 and person.Head <= 1.6, id .. ": o tamanho")
		t.check(person.Tool == nil and person.Swing == nil and person.Angry == nil, id .. ": atendente não bate em ninguém")
		local spot = person.Spot
		t.check(math.abs(spot.U) < 20 and spot.Up >= 0 and spot.Up < 4.5 and (if spot.Up > 0 then spot.Back >= 1.4 and spot.Back < 3.4 else spot.Back < 0), id .. ": o lugar dele")
		local main, count = {}, 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(not main[piece.limb] and piece.color ~= nil, id .. ": " .. piece.limb .. " repetido ou sem cor")
				main[piece.limb] = true
				count += 1
			end
		end
		t.eq(count, 15, id .. ": as 15 peças do corpo")
		local things = 0
		for _, points in WHO[id].Things do
			things += if points.Of then 0 else 1
		end
		t.eq(#VendorClips.Things[id], things, id .. ": o que ele segura")
	end

	---------------------------------------------------------------- as contas do corpo
	VendorClips.Register(BodyClips.Clips, LOOK)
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
		return BodyClips.Clips[VendorClips.Name(person.Id, kind)]
	end
	local function at(person: any, kind: string, seconds: number): { [string]: CF }
		return solve(person, BodyClips.Sample(clipOf(person, kind), seconds, {}))
	end
	local function toe(person: any, body: { [string]: CF }, side: string): V
		return point(body[side .. "Foot"], { (if side == "Right" then 0.39 else -0.39) * person.Scale[2], 0, -0.66 * person.Scale[2] })
	end
	-- o meio da cabeça, e um ponto do rosto (partes da meia altura dela)
	local function skull(person: any, body: { [string]: CF }, x: number, y: number, z: number): V
		local h = person.Head
		return point(body.Head, { 0.72 * h * x, 3.4 * person.Scale[1] + 0.8 * h * (1 + y), 0.68 * h * z })
	end
	-- a peça está à vista nessa hora? (sem linha no Props, sempre)
	local function shown(person: any, label: string?, kind: string, when: number): boolean
		local timed = false
		for _, row in person.Props or {} do
			if row.Label == label then
				timed = true
				if row.Kind == kind and when >= row.From and when < row.To then
					return true
				end
			end
		end
		return not timed
	end
	-- os pontos da coisa `i` no mundo
	local function held(person: any, body: { [string]: CF }, i: number): { V }
		local thing = VendorClips.Things[person.Id][WHO[person.Id].Things[i].Of or i]
		local hand = body[thing.Side .. "Hand"]
		local palm = point(hand, { (if thing.Side == "Right" then 1 else -1) * person.Scale[2], 1.65 * person.Scale[1], 0 })
		local r = mul(hand.r, turn(math.rad(thing.Grip[1]), math.rad(thing.Grip[2]), math.rad(thing.Grip[3])))
		local list = {}
		for k, p in ipairs(WHO[person.Id].Things[i]) do -- (os pontos; os rótulos ficam de fora)
			local q = rotate(r, p)
			list[k] = { palm[1] + q[1], palm[2] + q[2], palm[3] + q[3] }
		end
		return list
	end
	-- quanto giro separa duas poses, junta por junta
	local function gap(a: any, b: any): (number, string)
		local most, where = 0, ""
		for joint in byName do
			local v, w = a[joint] or { 0, 0, 0 }, b[joint] or { 0, 0, 0 }
			local r1, r2 = turn(math.rad(v[1]), math.rad(v[2]), math.rad(v[3])), turn(math.rad(w[1]), math.rad(w[2]), math.rad(w[3]))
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
	-- (o clipe diz os ângulos em radianos ou em graus? o Sample já devolve o que o BodyAnim usa)
	local function gapOf(a: any, b: any): (number, string)
		local function deg(p: any): any
			local out = {}
			for joint, v in p do
				out[joint] = { math.deg(v[1]), math.deg(v[2]), math.deg(v[3]) }
			end
			return out
		end
		return gap(deg(a), deg(b))
	end

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda, tem poucos quadros, e o pé não sai do lugar
	for kind in VendorClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	for _, person in LOOK.People do
		local home = at(person, "Idle", 0)
		for kind, rule in KINDS do
			local name = VendorClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.check(VendorClips.Kinds[kind] and clip ~= nil and name:sub(1, 3) == "Ven", "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			t.check(clip.Make ~= nil, name .. ": as contas têm de ficar para depois (ClipRig.Lazy)")
			local keys = clip.Make()
			t.check(#keys - 1 <= rule[4], ("%s: %d quadros"):format(name, #keys - 1))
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
					local p, q = toe(person, body, side), toe(person, home, side)
					local slide = math.sqrt((p[1] - q[1]) ^ 2 + (p[3] - q[3]) ^ 2)
					if kind == "Scare" then
						t.check(p[2] > -0.06 and slide < 0.6, ("%s em %.2f: o pé foi parar longe"):format(name, when))
					else
						t.check(math.abs(p[2]) < 0.06, ("%s em %.2f: o pé (%s) sai %.2f do chão"):format(name, when, side, p[2]))
						t.check(slide < 0.3, ("%s em %.2f: o pé (%s) escorrega %.2f"):format(name, when, side, slide))
					end
				end
			end
			if clip.Looped then
				local a, b = BodyClips.Sample(clip, 0, {}), BodyClips.Sample(clip, clip.Length - 1e-4, {})
				for joint, v in a do
					for k, n in v do
						t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
					end
				end
			end
		end
		-- quem manda em quem: o susto por cima de tudo, o resto por cima da mania
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Greet") and p("Greet") == p("Hide") and p("Hide") == p("Peek") and p("Peek") == p("Rise") and p("Rise") < p("Scare"), person.Id .. ": a ordem dos clipes")
		t.eq(VendorClips.Rate(person, "Idle", 30), 1, "ninguém anda: o tempo é o dele")
		-- um emenda no outro: o levantar acaba onde a mania começa, e o espiar sai do escondido e volta para ele
		for _, pair in { { "Rise", 1, "Idle", 0, 22 }, { "Hide", 0, "Rise", 0, 22 }, { "Hide", 0, "Peek", 0, 22 }, { "Peek", 1, "Hide", 0, 22 } } do
			local a, b = clipOf(person, pair[1]), clipOf(person, pair[3])
			local far, joint = gapOf(BodyClips.Sample(a, math.max(0, a.Length * pair[2] - 1e-4), {}), BodyClips.Sample(b, b.Length * pair[4], {}))
			t.check(far < pair[5], ("%s: do %s para o %s, %s pula %.0f graus"):format(person.Id, pair[1], pair[3], joint, far))
		end
	end

	---------------------------------------------------------------- o assalto: escondido, o rosto inteiro fica atrás do balcão; espiando, o olho passa dele, e a boca não
	for _, person in LOOK.People do
		local who = WHO[person.Id]
		local hide, peek = clipOf(person, "Hide"), clipOf(person, "Peek")
		local stood = skull(person, at(person, "Idle", 0), 0, 0, 0)[2]
		local top = if who.Top then who.Top - person.Spot.Up else 0.72 * stood -- (quem não tem balcão se encolhe de cócoras)
		t.check(stood > top + 1, person.Id .. ": em pé, o rosto não passa do balcão")
		for i = 0, 20 do
			local body = at(person, "Hide", hide.Length * i / 21)
			if not who.Top then
				local low = skull(person, body, 0, 0, 0)[2]
				t.check(low < 0.7 * stood, ("%s: de cócoras, a cabeça só desce de %.2f para %.2f"):format(person.Id, stood, low))
			end
			for _, p in if who.Top then { { 0, 0.4, -1 }, { 0.6, 0.35, -0.75 }, { -0.6, 0.35, -0.75 } } else {} do
				local high = skull(person, body, p[1], p[2], p[3])[2]
				t.check(high < top - 0.05, ("%s: escondido, o rosto aparece %.2f por cima do balcão"):format(person.Id, high - top))
			end
			-- o ponto mais alto da cabeça, em pé ou deitada
			local r, h = body.Head.r, person.Head
			local crown = skull(person, body, 0, 0, 0)[2] + math.sqrt((0.72 * h * r[4]) ^ 2 + (0.8 * h * r[5]) ^ 2 + (0.68 * h * r[6]) ^ 2) - top
			t.check(crown < (who.Crown or 0.1), ("%s: escondido, o alto da cabeça aparece %.2f por cima do balcão"):format(person.Id, crown))
		end
		local seen = { false, false }
		for i = 0, 44 do
			local body = at(person, "Peek", math.min(peek.Length * i / 44, peek.Length - 1e-4))
			local eye = skull(person, body, 0, 0.09, -1)[2]
			if eye > top + 0.05 then
				-- para onde ele olha: um lado e o outro
				local side = body.Head.r[3] -- (o x do z da cabeça: positivo quando ela vira para a esquerda dele)
				seen[1], seen[2] = seen[1] or side > 0.2, seen[2] or side < -0.2
			end
			t.check(skull(person, body, 0, -0.5, -1)[2] < top + 0.75, person.Id .. ": espiando, ele sai inteiro de trás do balcão")
		end
		t.check(seen[1] and seen[2], person.Id .. ": espiando, ele não olha para os dois lados")
	end

	---------------------------------------------------------------- o que vai na mão não entra na cabeça nem fica na frente dos olhos a mania inteira; o punho não dobra para trás
	local function depth(person: any, body: { [string]: CF }, p: V): number
		local c = skull(person, body, 0, 0, 0)
		local r, d = body.Head.r, { p[1] - c[1], p[2] - c[2], p[3] - c[3] }
		local h = person.Head
		local x, y, z = (r[1] * d[1] + r[4] * d[2] + r[7] * d[3]) / 0.72, (r[2] * d[1] + r[5] * d[2] + r[8] * d[3]) / 0.8, (r[3] * d[1] + r[6] * d[2] + r[9] * d[3]) / 0.68
		return 0.7 * (h - math.sqrt(x * x + y * y + z * z))
	end
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local covered = 0
			for i = 0, 80 do
				local when = math.min(clip.Length * i / 80, clip.Length - 1e-5)
				local body = at(person, kind, when)
				local eye, hides = skull(person, body, 0, 0.1, -1), false
				for n, thing in WHO[person.Id].Things do
					if thing.Eaten == kind or (thing.Label and not shown(person, thing.Label, kind, when)) then
						continue
					end
					for k, p in held(person, body, n) do
						local deep = depth(person, body, p)
						t.check(deep < 0.16, ("%s%s em %.2f: a coisa %d (ponto %d) entra %.2f na cabeça"):format(person.Id, kind, when, n, k, deep))
						hides = hides or (math.abs(p[1] - eye[1]) < 0.4 * person.Head and math.abs(p[2] - eye[2]) < 0.22 * person.Head and p[3] < eye[3])
					end
				end
				covered += if hides then 1 / 81 else 0
			end
			t.check(covered < 0.25, ("%s%s: o que ele segura fica na frente dos olhos (%.0f%% do tempo)"):format(person.Id, kind, 100 * covered))
			for _, side in { "Right", "Left" } do
				local sum, worst, worstAt = 0, 0, 0
				for i = 0, 59 do
					local body = at(person, kind, clip.Length * i / 60)
					local fore, fist = body[side .. "LowerArm"].r, body[side .. "Hand"].r
					local bend = math.deg(math.acos(math.clamp(fore[2] * fist[2] + fore[5] * fist[5] + fore[8] * fist[8], -1, 1)))
					sum += bend / 60
					if bend > worst then
						worst, worstAt = bend, clip.Length * i / 60
					end
				end
				t.check(sum < 70 and worst < 92, ("%s%s: o punho (%s) dobra %.0f graus em %.2f (em média, %.0f)"):format(person.Id, kind, side, worst, worstAt, sum))
			end
		end
	end

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local keys = clip.Make()
			for i = 2, #keys do
				local from, to = keys[i - 1].T, keys[i].T
				local walked: { [string]: number }, before, first = {}, nil :: any, nil :: any
				for step = 0, 8 do
					local now = table.clone(BodyClips.Sample(clip, math.min(from + (to - from) * step / 8, clip.Length - 1e-5), {}))
					for joint, v in before or {} do
						walked[joint] = (walked[joint] or 0) + (gapOf({ [joint] = v }, { [joint] = now[joint] }))
					end
					before = now
					first = first or now
				end
				for joint, sum in walked do
					local straight = gapOf({ [joint] = first[joint] }, { [joint] = before[joint] })
					t.check(sum < 1.35 * straight + 35, ("%s%s em %.2f: %s anda %.0f graus para chegar a %.0f"):format(person.Id, kind, from, joint, sum, straight))
				end
			end
		end
	end

	---------------------------------------------------------------- o Wellington some com topete e tudo e filma o assalto: a câmera do celular da direita fica por cima do balcão, virada para a rua
	do
		local person = LOOK.People[table.find(ORDER, "Eletronicos") :: number]
		local top = WHO.Eletronicos.Top - person.Spot.Up
		for i = 0, 20 do
			local body = at(person, "Hide", clipOf(person, "Hide").Length * i / 21)
			for _, p in WHO.Eletronicos.Hair do
				t.check(skull(person, body, p[1], p[2], p[3])[2] < top, "Wellington: escondido, o topete aparece por cima do balcão")
			end
			local phone = held(person, body, 1)
			local lens, screen = phone[#phone], phone[6]
			t.check(lens[2] > top + 0.35, ("Wellington: a câmera só passa %.2f do balcão"):format(lens[2] - top))
			t.check(lens[3] - screen[3] < -0.12, "Wellington: a câmera não está virada para a rua")
		end
	end

	---------------------------------------------------------------- a Rosinha dirige: a mão corre pelo aro do volante de verdade (o do BalcaoPosto), e só sai dele para xingar e para puxar a cordinha
	do
		local person = LOOK.People[table.find(ORDER, "Posto") :: number]
		local wheel = { High = 7.35, Deep = 0.72, Radius = 1.18, Up = { 0, 0.883, -0.469 }, Face = { 0, 0.469, 0.883 } } -- (conferido com o desenho dele no test_atendentes_barraca.py)
		local function off(body: { [string]: CF }, side: string): number
			local palm = point(body[side .. "Hand"], { (if side == "Right" then 1 else -1) * person.Scale[2], 1.65 * person.Scale[1], 0 })
			local d = { palm[1], palm[2] + person.Spot.Up - wheel.High, palm[3] + person.Spot.Back - wheel.Deep }
			local x, y, z = d[1], d[2] * wheel.Up[2] + d[3] * wheel.Up[3], d[2] * wheel.Face[2] + d[3] * wheel.Face[3]
			return math.sqrt((math.sqrt(x * x + y * y) - wheel.Radius) ^ 2 + z * z)
		end
		local idle, angry, turned = clipOf(person, "Idle"), 0, { 0, 0 }
		for i = 0, 159 do
			local body = at(person, "Idle", idle.Length * i / 160)
			local right, left = off(body, "Right"), off(body, "Left")
			t.check(right < 0.2, ("PostoIdle em %.2f: a mão direita está a %.2f do volante"):format(idle.Length * i / 160, right))
			angry += if left > 0.2 then 1 / 160 else 0
			local tilt = body.UpperTorso.r[4] -- (o ombro direito mais alto: ela se joga para a esquerda dela)
			turned = { math.max(turned[1], tilt), math.min(turned[2], tilt) }
		end
		t.check(angry > 0.08 and angry < 0.25, ("a mão esquerda fica %.0f%% do tempo fora do volante"):format(100 * angry))
		t.check(turned[1] > 0.25 and turned[2] < -0.35, "na curva ela vai com o corpo inteiro, para um lado e para o outro")
		for i = 0, 20 do
			t.check(off(at(person, "Greet", clipOf(person, "Greet").Length * i / 21), "Right") < 0.2, "no cumprimento, uma mão fica no volante")
		end
	end

	---------------------------------------------------------------- o Monsieur Quilate: a bandeja é uma só (na mão ou na cabeça) e o diamante também (nela ou na bochecha); no assalto ela é o telhado dele
	do
		local person = LOOK.People[table.find(ORDER, "Joalheria") :: number]
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local both = 0
			for i = 0, 400 do
				local when = clip.Length * i / 400
				local tray, lid = shown(person, "HandLBandeja", kind, when), shown(person, "HandLTampa", kind, when)
				t.check(tray ~= lid, ("Joalheria%s em %.2f: duas bandejas, ou nenhuma"):format(kind, when))
				local stone, cheek = shown(person, "HandLDiamante", kind, when), shown(person, "HeadBochecha", kind, when)
				t.check(stone or cheek, ("Joalheria%s em %.2f: cadê o diamante?"):format(kind, when))
				t.check(tray or cheek, ("Joalheria%s em %.2f: a bandeja na cabeça e a bochecha murcha"):format(kind, when))
				t.check(not (lid and shown(person, "HeadTopete", kind, when)), ("Joalheria%s em %.2f: o topete atravessa a bandeja"):format(kind, when))
				both += if stone and cheek then clip.Length / 400 else 0
			end
			t.check(both < 0.04, ("Joalheria%s: o diamante fica %.2f s na bandeja e na bochecha"):format(kind, both))
		end
		for _, kind in { "Hide", "Peek" } do
			local clip = clipOf(person, kind)
			for i = 0, 30 do
				local body = at(person, kind, math.min(clip.Length * i / 30, clip.Length - 1e-5))
				local roof, c, r, h = held(person, body, 2)[1], skull(person, body, 0, 0, 0), body.Head.r, person.Head
				local crown = c[2] + math.sqrt((0.72 * h * r[4]) ^ 2 + (0.8 * h * r[5]) ^ 2 + (0.68 * h * r[6]) ^ 2)
				local off = math.sqrt((roof[1] - c[1]) ^ 2 + (roof[3] - c[3]) ^ 2)
				t.check(roof[2] > crown - 0.12 and roof[2] < crown + 0.6 and off < 1.1, ("Joalheria%s: a bandeja está a %.2f do alto da cabeça e %.2f para o lado"):format(kind, roof[2] - crown, off))
			end
		end
		-- a mania: ele bafora bem em cima da pedra, e a mão da flanela não sai de cima dela enquanto esfrega
		local mouth, stone = skull(person, at(person, "Idle", 1.36), 0, -0.6, -0.9), held(person, at(person, "Idle", 1.36), 3)[1]
		t.check(math.sqrt((mouth[1] - stone[1]) ^ 2 + (mouth[2] - stone[2]) ^ 2 + (mouth[3] - stone[3]) ^ 2) < 1.1, "Joalheria: ele bafora longe da pedra")
		-- a nuvenzinha do bafo nasce no meio da mão que espera ao lado da pedra: perto da boca e acima da bandeja (a da outra mão ficaria escondida embaixo dela)
		for _, row in person.Beats do
			if row.Puff then
				local body = at(person, row.Kind, row.At)
				local from = point(body[row.Puff], { (if row.Puff == "RightHand" then 1 else -1) * person.Scale[2], 1.65 * person.Scale[1], 0 })
				local lips, rim = skull(person, body, 0, -0.6, -0.9), -math.huge
				for _, p in held(person, body, 1) do
					rim = math.max(rim, p[2])
				end
				local gap = math.sqrt((from[1] - lips[1]) ^ 2 + (from[2] - lips[2]) ^ 2 + (from[3] - lips[3]) ^ 2)
				t.check(gap < 1.25 and from[2] > rim, ("Joalheria: a nuvenzinha do bafo sai a %.1f da boca, %.1f acima da bandeja"):format(gap, from[2] - rim))
			end
		end
		local walked, last = 0, nil :: V?
		for i = 0, 60 do
			local body = at(person, "Idle", 1.8 + 1.65 * i / 60)
			local palm, points = point(body.RightHand, { person.Scale[2], 1.65 * person.Scale[1], 0 }), held(person, body, 3)
			local mid = { (points[1][1] + points[10][1]) / 2, points[1][2] - 0.4, (points[1][3] + points[10][3]) / 2 }
			local d = { palm[1] - mid[1], palm[2] - mid[2], palm[3] - mid[3] }
			t.check(math.sqrt(d[1] ^ 2 + d[2] ^ 2 + d[3] ^ 2) < 1.45, "Joalheria: a flanela está longe do diamante")
			walked += if last then math.sqrt((d[1] - last[1]) ^ 2 + (d[2] - last[2]) ^ 2 + (d[3] - last[3]) ^ 2) else 0
			last = d
		end
		t.check(walked > 3, ("Joalheria: ele lustra o diamante parado (%.1f)"):format(walked))
		-- ele fica ao lado do balcão, virado para o tapete do meio: quem entra (a câmera na porta, a uns 9 studs do chão) vê a cara dele, o olho do monóculo e a
		-- boca, e não o diamante na frente dela
		local hidden = { 0, 0 }
		for i = 0, 80 do
			local body = at(person, "Idle", 8 * i / 81)
			local points = held(person, body, 3)
			local stone = { (points[6][1] + points[7][1]) / 2, (points[6][2] + points[7][2]) / 2, (points[6][3] + points[7][3]) / 2 }
			for n, spot in { skull(person, body, 0.39, 0.09, -0.92), skull(person, body, 0, -0.6, -0.9) } do
				local way, to = { -person.Spot.U - spot[1], 9 - spot[2], -24 - person.Spot.Back - spot[3] }, { stone[1] - spot[1], stone[2] - spot[2], stone[3] - spot[3] }
				local k = (way[1] * to[1] + way[2] * to[2] + way[3] * to[3]) / (way[1] ^ 2 + way[2] ^ 2 + way[3] ^ 2)
				local off = math.sqrt((to[1] - way[1] * k) ^ 2 + (to[2] - way[2] * k) ^ 2 + (to[3] - way[3] * k) ^ 2)
				hidden[n] += if k > 0 and off < 0.9 then 1 / 81 else 0
			end
		end
		t.check(hidden[1] < 0.1 and hidden[2] < 0.35, ("Joalheria: para quem entra, o diamante tapa o olho dele em %.0f%% da mania e a boca em %.0f%%"):format(100 * hidden[1], 100 * hidden[2]))
	end

	---------------------------------------------------------------- quem está perto puxa o olhar (a tela soma até 30 graus no pescoço): nem assim o que ele segura entra na cabeça
	do
		local G = Config.Counter.Gaze
		for _, person in LOOK.People do
			for _, kind in { "Idle", "Greet" } do
				local clip = clipOf(person, kind)
				for i = 0, 80 do
					local when = math.min(clip.Length * i / 80, clip.Length - 1e-5)
					for _, side in { -1, 1 } do
						local body = at(person, kind, when)
						body.Head = { r = mul(body.Head.r, turn(0, side * math.rad(G.Turn) * G.Share, 0)), o = body.Head.o } -- (o pescoço está no eixo do boneco: o lugar não muda)
						for n, thing in WHO[person.Id].Things do
							if not thing.Label or shown(person, thing.Label, kind, when) then
								for k, p in held(person, body, n) do
									local deep = depth(person, body, p)
									t.check(deep < 0.22, ("%s%s em %.2f, virado para o lado %d: a coisa %d (ponto %d) entra %.2f na cabeça"):format(person.Id, kind, when, side, n, k, deep))
								end
							end
						end
					end
				end
			end
		end
	end

	---------------------------------------------------------------- as peças de um momento e os sons
	for _, person in LOOK.People do
		for _, row in person.Props or {} do
			local clip = clipOf(person, row.Kind)
			t.check(clip ~= nil and row.From >= 0 and row.From < clip.Length and row.To > row.From, person.Id .. ": o trecho de " .. row.Label)
			t.check(row.To <= clip.Length + 1e-6 or row.To == 9, person.Id .. ": 9 é até o fim (o último quadro também): " .. row.Label)
		end
		for _, row in person.Beats or {} do
			local clip = clipOf(person, row.Kind)
			t.check(clip ~= nil and row.At >= 0 and row.At < clip.Length, person.Id .. ": o momento de um som")
			if row.Sound then
				t.check(Config.Sounds[row.Sound] ~= nil and Config.Sounds[row.Sound] ~= "", person.Id .. ": som que não existe: " .. row.Sound)
				t.check(row.Volume > 0 and row.Volume <= 0.3 and row.Speed > 0.4 and row.Speed < 2.5, person.Id .. ": o som " .. row.Sound .. " tem de ser baixinho")
			else
				t.check(limbs[row.Puff] == true and #row.Color == 3, person.Id .. ": a poeirinha sai de onde?")
			end
		end
	end

	---------------------------------------------------------------- um não se mexe como o outro
	for _, kind in { "Idle", "Greet", "Hide", "Peek" } do
		for i = 1, #LOOK.People do
			for k = i + 1, #LOOK.People do
				local one, two = clipOf(LOOK.People[i], kind), clipOf(LOOK.People[k], kind)
				local sum = 0
				for step = 0, 15 do
					sum += (gapOf(BodyClips.Sample(one, one.Length * step / 16, {}), BodyClips.Sample(two, two.Length * step / 16, {})))
				end
				t.check(sum / 16 > 35, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, LOOK.People[i].Id, LOOK.People[k].Id, sum / 16))
			end
		end
	end
end
