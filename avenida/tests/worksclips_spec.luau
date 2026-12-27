--[[
	O pedreiro do café (Config.WorksLook, Shared/WorksClips): a ficha (o lugar na calçada, em vez de um balcão), os seis clipes que o Clerks conta com eles, o laço e as
	emendas (com as mesmas peças na mão dos dois lados), a bota que não sai do lugar, e a piada: ele sentado, a caneca na boca de olho fechado, a caneca de cabeça para baixo
	quando ele olha a hora; e, quando alguém chega, o pulo, a caneca atrás das costas, a colher trabalhando no ar e a olhada para o lado da rua.
	O modelo de verdade nessas poses, na calçada de verdade, é o test_pedreiro.py; quem põe na rua e toca é o Clerks (clerks_spec).
]]

-- tipo = { duração mínima, máxima, repete?, quadros no máximo }
local KINDS = {
	Idle = { 6, 8, true, 91 }, Greet = { 1.6, 2.2, false, 31 }, Scare = { 0.5, 0.5, false, 31 }, Hide = { 0.8, 1.2, true, 31 }, Peek = { 2.2, 2.2, false, 31 },
	Rise = { 0.9, 0.9, false, 31 },
}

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
	local ClipRig = t.require("ReplicatedStorage/Shared/ClipRig")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local WorksClips = t.require("ReplicatedStorage/Shared/WorksClips")
	local LOOK = Config.WorksLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 1, "um só: a piada é ele não vir")
	local person = LOOK.People[1]
	t.eq(person.Id, "Pedreiro", "quem é")
	t.eq(person.Kind, "Obra", "onde trabalha (ou não)")
	t.eq(person.Name, "Seu Pedro", "o nome")
	t.eq(person.Model, "ObrPedreiro", "o modelo dele")
	t.check(Config.Models.ObrPedreiro ~= nil and ModelNames.ServerOnly("ObrPedreiro"), "ObrPedreiro fora do Config.Models, ou indo para as telas")
	t.check(person.Spot == nil and #person.Place == 4, "ele não tem loja: tem um lugar na calçada")
	for i, v in { 1477.3, 0.3, 26.6, 90 } do
		t.eq(person.Place[i], v, "o lugar embaixo do papel, olhando para quem vem pela avenida")
	end
	t.check(person.Tool == nil and person.Swing == nil and person.Angry == nil and person.Hat == nil, "não bate em ninguém nem perde o capacete")
	t.check(person.Eyes == true and #person.Wink == 1 and type(person.Scream) == "string", "falta uma cara")
	for _, label in { person.Wink[1], person.Scream } do
		t.check(PedRig.Limb(label) == "Head", label .. " não é da cabeça")
	end
	local limbs = 0
	for _, piece in PedRig.Pieces(LOOK, person) do
		if piece.main then
			t.check(piece.color ~= nil, piece.limb .. " sem cor")
			limbs += 1
		end
	end
	t.eq(limbs, 15, "as 15 peças do corpo")

	---------------------------------------------------------------- as contas do corpo
	WorksClips.Register(BodyClips.Clips, LOOK)
	local function clipOf(kind: string): any
		return BodyClips.Clips[WorksClips.Name(person.Id, kind)]
	end
	for kind in WorksClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
		t.check(clipOf(kind).Make ~= nil, kind .. ": faz as contas logo na entrada do jogo")
		ClipRig.Warm(clipOf(kind))
	end
	t.eq(WorksClips.Rate(person, "Idle", 20), 1, "aqui ninguém anda")
	local up, side = person.Scale[1], person.Scale[2]
	-- onde fica cada membro na pose (no quadro dele: -z é a frente, a direita dele é +x): só a raiz anda, e o tanto dela é do boneco padrão
	local function solve(pose: any): { [string]: CF }
		local out: { [string]: CF } = { HumanoidRootPart = { r = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }, o = { 0, 0, 0 } } }
		for _, j in joints do
			local at, v, from = { j.at[1] * side, j.at[2] * up, j.at[3] * side }, pose[j.name] or { 0, 0, 0 }, out[j.parent]
			local r = mul(from.r, turn(v[1], v[2], v[3]))
			local a = if j.name == "Root" then point(from, { at[1] + (v[4] or 0) * up, at[2] + (v[5] or 0) * up, at[3] + (v[6] or 0) * up }) else point(from, at)
			local b = rotate(r, at)
			out[j.child] = { r = r, o = { a[1] - b[1], a[2] - b[2], a[3] - b[3] } }
		end
		return out
	end
	local function sample(kind: string, seconds: number): any
		local clip = clipOf(kind)
		return table.clone(BodyClips.Sample(clip, math.min(seconds, clip.Length - 1e-5), {}))
	end
	-- a sola de um pé: a altura do ponto mais baixo dela, e onde está a ponta do pé (x, z)
	local function sole(body: { [string]: CF }, foot: string): (number, number, number)
		local k, low = if foot == "Right" then 1 else -1, math.huge
		for _, x in { 0.2, 0.39, 0.58 } do
			for _, d in { -0.66, -0.4, 0, 0.36 } do
				low = math.min(low, point(body[foot .. "Foot"], { x * k * side, 0, d * side })[2])
			end
		end
		local toe = point(body[foot .. "Foot"], { 0.39 * k * side, 0, -0.66 * side })
		return low, toe[1], toe[3]
	end
	local function palm(body: { [string]: CF }, hand: string): V
		return point(body[hand .. "Hand"], { (if hand == "Right" then 0.99 else -0.99) * side, 1.66 * up, 0 })
	end
	local function skull(body: { [string]: CF }, y: number, z: number): V -- na cabeça dele (y a partir do pescoço, no boneco padrão)
		return point(body.Head, { 0, 3.4 * up + y * person.Head, z * person.Head })
	end
	local function look(body: { [string]: CF }): (number, number) -- para onde a cara olha: { graus para a esquerda dele, graus para cima }
		local v = rotate(body.Head.r, { 0, 0, -1 })
		return math.deg(math.atan2(-v[1], -v[3])), math.deg(math.asin(math.clamp(v[2], -1, 1)))
	end
	local function far(a: V, b: V): number
		return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
	end
	-- a maior diferença de giro entre duas poses, e em que junta (graus); only = só estas juntas
	local function gap(a: any, b: any, only: { [string]: any }?): (number, string)
		local most, where = 0, ""
		for joint in only or byName do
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

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind, rule in KINDS do
		local name, clip = "ObrPedreiro" .. kind, clipOf(kind)
		t.eq(WorksClips.Name(person.Id, kind), name, "o nome do clipe")
		t.check(WorksClips.Kinds[kind] and clip ~= nil, "falta o clipe " .. name)
		t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
		t.eq(clip.Looped, rule[3], name .. ": repete?")
		t.check(#clip.Keys >= 12 and #clip.Keys <= rule[4], ("%s tem %d quadros"):format(name, #clip.Keys))
		local lowest, palms = math.huge, math.huge
		for i = 0, 160 do
			local pose = sample(kind, clip.Length * i / 160)
			for joint, v in pose do
				t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
				for k, n in v do
					t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
					t.check(k < 4 or joint == "Root" or math.abs(n) < 1e-6, ("%s: %s sai do lugar, e no jogo só a raiz anda"):format(name, joint))
				end
			end
			local body = solve(pose)
			for _, foot in { "Right", "Left" } do
				lowest = math.min(lowest, (sole(body, foot)))
				palms = math.min(palms, palm(body, foot)[2])
			end
		end
		t.check(lowest > -0.08 and lowest < 0.05, ("%s: a sola fica a %.2f do chão"):format(name, lowest))
		t.check(palms > 0.33, ("%s: a mão entra no chão (%.2f)"):format(name, palms))
		if clip.Looped then
			local a, b = sample(kind, 0), sample(kind, clip.Length - 1e-4)
			for joint, v in a do
				for k, n in v do
					t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
				end
			end
		end
	end
	local p = function(kind: string): number
		return clipOf(kind).Priority
	end
	t.check(p("Idle") < p("Greet") and p("Greet") < p("Scare") and p("Hide") < p("Scare"), "a ordem dos clipes")

	---------------------------------------------------------------- as peças de momento e os sons caem dentro do clipe
	local rows: { [string]: { any } } = {}
	for _, prop in person.Props do
		local own = clipOf(prop.Kind)
		t.check(own ~= nil and prop.From >= 0 and prop.From < prop.To and prop.To <= 9 + 1e-6, ("%s em %s de %.2f a %.2f"):format(prop.Label, prop.Kind, prop.From, prop.To))
		t.check(prop.From < own.Length and (prop.To <= own.Length or prop.To == 9), ("%s: ou acaba dentro do %s, ou vai até o fim (9)"):format(prop.Label, prop.Kind))
		t.check(PedRig.Limb(prop.Label) ~= nil, prop.Label .. " não diz o membro")
		t.check(prop.Label ~= person.Scream, "a boca do susto não pode sumir")
		local key = prop.Label .. prop.Kind
		for _, other in rows[key] or {} do
			t.check(prop.From >= other.To - 1e-6 or prop.To <= other.From + 1e-6, ("%s tem duas horas por cima uma da outra em %s"):format(prop.Label, prop.Kind))
		end
		rows[key] = rows[key] or {}
		table.insert(rows[key], prop)
		if prop.Grow then
			local stays = false
			for _, other in person.Props do
				stays = stays or (other.Label == prop.Label and other.Kind == prop.Kind and not other.Grow and math.abs(other.From - prop.To) < 1e-6)
			end
			t.check(stays, ("%s cresce e some em %.2f"):format(prop.Label, prop.To))
		end
	end
	for _, beat in person.Beats do
		local own = clipOf(beat.Kind)
		t.check(own ~= nil and beat.At >= 0 and beat.At < own.Length, ("o momento de %.2f em %s"):format(beat.At, beat.Kind))
		t.check((beat.Sound ~= nil) ~= (beat.Puff ~= nil), "o momento é um som ou uma poeirinha")
		if beat.Sound then
			t.check(Config.Sounds[beat.Sound] ~= nil, "o som " .. beat.Sound .. " não existe")
			t.check(beat.Volume > 0 and beat.Volume <= 0.35 and beat.Speed > 0.4 and beat.Speed < 2.5, "som alto demais")
			t.check(beat.Kind ~= "Idle", "a mania se repete o dia inteiro: nela, silêncio")
		else
			t.check(beat.Puff == "RightHand" or beat.Puff == "LeftHand", "a poeirinha sai da mão (a que sai do meio da cabeça fica dentro dela, e ninguém vê)")
		end
	end
	-- o que está aceso naquele instante, em ordem
	local function lit(kind: string, at: number): string
		local on = {}
		for _, prop in person.Props do
			if prop.Kind == kind and prop.From <= at and at < prop.To then
				table.insert(on, prop.Label)
			end
		end
		table.sort(on)
		return table.concat(on, " ")
	end

	---------------------------------------------------------------- uma cena emenda na outra, na ordem em que a tela toca (Shared/CounterRules), com as mesmas peças na mão
	local function join(from: string, atEnd: boolean, to: string)
		local when = if atEnd then clipOf(from).Length - 1e-5 else 0
		local a, b = sample(from, when), sample(to, 0)
		local wide, joint = gap(a, b)
		t.check(wide < 9, ("de %s para %s, %s pula %.0f graus"):format(from, to, joint, wide))
		for k = 4, 6 do
			t.check(math.abs((a.Root[k] or 0) - (b.Root[k] or 0)) < 0.06, ("de %s para %s o corpo pula"):format(from, to))
		end
		t.eq(lit(from, when), lit(to, 0), ("de %s para %s a mão troca de coisa"):format(from, to))
	end
	join("Idle", false, "Greet")
	join("Idle", false, "Scare")
	join("Greet", true, "Idle")
	join("Scare", true, "Hide")
	join("Hide", false, "Peek")
	join("Peek", true, "Hide")
	join("Hide", false, "Rise")
	join("Rise", true, "Idle")

	---------------------------------------------------------------- a mania: sentado o tempo todo, a bota plantada, e a história em ordem
	local standing = skull(solve({}), 0.8, 0)[2]
	t.check(standing < 3.4 + 0.8 - 0.1 and side > 1.05, ("em pé, o meio da cara dele fica a %.1f do chão: ele é baixinho e largo"):format(standing)) -- (a de um jogador, a 4,2)
	local first, home = sample("Idle", 0), { 0, 0 }
	do
		local _, x, z = sole(solve(first), "Right")
		home = { x, z }
	end
	local slid, busy, kicked = 0, 0, 0
	for i = 0, 159 do
		local at = 8 * i / 160
		local pose = sample("Idle", at)
		local body = solve(pose)
		local seat = point(body.LowerTorso, { 0, 1.7 * up, 0 })
		t.check(seat[2] > 0.82 and seat[2] < 1.27 and seat[3] > 0.37 and seat[3] < 0.94, ("em %.1f ele não está sentado no balde (altura %.2f, fundo %.2f)"):format(at, seat[2], seat[3]))
		local low, x, z = sole(body, "Right")
		slid = math.max(slid, math.abs(x - home[1]), math.abs(z - home[2]), math.abs(low))
		kicked = math.max(kicked, (sole(body, "Left")))
		busy = math.max(busy, (gap(first, pose, { RightShoulder = true, LeftShoulder = true, RightElbow = true, LeftElbow = true })))
	end
	t.check(slid < 0.1, ("a bota sai %.2f do lugar"):format(slid))
	t.check(busy > 60, ("cadê a mania? (%.0f graus)"):format(busy))
	t.check(kicked > 0.33, ("o pé molhado só sobe %.2f"):format(kicked))
	-- a garrafa vira de boca para baixo enquanto o café cai, e a caneca está embaixo dela
	local function tip(body: { [string]: CF }, hand: string): number -- a coisa na mão: 1 em pé, -1 de cabeça para baixo (o "para cima" dela é o -z da mão)
		return rotate(body[hand .. "Hand"].r, { 0, 0, -1 })[2]
	end
	for _, prop in person.Props do
		if prop.Label == "HandRFio" then
			for k = 0, 4 do
				local body = solve(sample("Idle", prop.From + (prop.To - prop.From) * k / 4))
				t.check(tip(body, "Right") < 0, "o café cai de uma garrafa em pé")
				t.check(tip(body, "Left") > 0.9, "a caneca está torta embaixo da garrafa")
			end
		elseif prop.Label == "HandLJorro" then
			for k = 0, 4 do
				t.check(tip(solve(sample("Idle", prop.From + (prop.To - prop.From) * k / 4)), "Left") < -0.8, "o café cai de uma caneca em pé")
			end
		elseif prop.Label == "HeadPisca" then
			-- de olho fechado, a caneca está na boca e a cara vai para o céu
			local highest = -90
			for k = 1, 5 do
				local body = solve(sample("Idle", prop.From + (prop.To - prop.From) * k / 8))
				highest = math.max(highest, (select(2, look(body))))
				t.check(far(palm(body, "Left"), skull(body, 0.4, -0.7)) < 1.6, "de olho fechado sem a caneca na boca")
			end
			t.check(highest > 12, ("o gole comprido só levanta a cara %.0f graus"):format(highest))
		end
	end
	t.check(select(1, look(solve(sample("Idle", 4.7)))) > 15, "na hora do relógio ele olha para o pulso da caneca")
	t.check(select(2, look(solve(sample("Idle", 5.5)))) < select(2, look(solve(sample("Idle", 0)))) + 30, "percebeu: a cara não vai para o céu")

	---------------------------------------------------------------- alguém chegou: o pulo, a caneca nas costas, a colher no ar e a olhada
	local sits = skull(solve(first), 0.8, 0)[2]
	local air, tall, strokes, going, before, aside, wall = 0, 0, 0, 0, nil :: number?, 0, 0
	local hidden, work = 0, 0
	for i = 0, 220 do
		local at = 2.2 * i / 220
		local body = solve(sample("Greet", at))
		air = math.max(air, math.min((sole(body, "Right")), (sole(body, "Left"))))
		tall = math.max(tall, skull(body, 0.8, 0)[2])
		local trunk = body.UpperTorso
		if at > 0.45 and at < 1.55 then
			-- no quadro do tronco: a caneca atrás dele, a mão da colher na frente
			local function own(q: V): V
				local d, r = { q[1] - trunk.o[1], q[2] - trunk.o[2], q[3] - trunk.o[3] }, trunk.r
				return { r[1] * d[1] + r[4] * d[2] + r[7] * d[3], r[2] * d[1] + r[5] * d[2] + r[8] * d[3], r[3] * d[1] + r[6] * d[2] + r[9] * d[3] }
			end
			hidden += if own(palm(body, "Left"))[3] > 0.29 then 1 else 0
			work += if own(palm(body, "Right"))[3] < -0.41 or at < 0.7 then 1 else 0
			local y = palm(body, "Right")[2]
			if before and at > 0.72 and math.abs(y - before) > 1e-3 then
				local way = if y > before then 1 else -1
				strokes += if way ~= going then 1 else 0
				going = way
			end
			before = y
			local yaw = look(body)
			aside, wall = math.min(aside, yaw), math.max(wall, yaw)
		end
	end
	t.check(air > 0.16, ("o susto só tira o pé %.2f do chão"):format(air))
	t.check(tall > sits + 0.37 and tall < standing + 0.5, ("ele não fica em pé: a cabeça vai de %.1f a %.1f"):format(sits, tall))
	t.check(hidden >= 100, ("a caneca só fica atrás das costas em %d de 110 instantes"):format(hidden))
	t.check(work >= 105, ("a colher só trabalha na frente em %d de 110 instantes"):format(work))
	t.check(strokes >= 6, ("a colher muda de rumo %d vezes: isso é trabalhar devagar"):format(strokes))
	t.check(wall > 45 and aside < -5, ("trabalha virado para %.0f graus e só olha até %.0f"):format(wall, aside))

	---------------------------------------------------------------- ninguém assalta ali, mas o Clerks conta com as quatro: some atrás do balde, espia dos dois lados
	local crouched, left, right, peeks = 0, 0, 0, 0
	for i = 0, 12 do
		local body = solve(sample("Hide", i / 12))
		crouched = math.max(crouched, skull(body, 0.8, 0)[2])
		t.check(body.LowerTorso.o[3] > 1.3, "ele se esconde na frente do balde")
	end
	for i = 0, 40 do
		local body = solve(sample("Peek", 2.2 * i / 40))
		local yaw = look(body)
		left, right, peeks = math.max(left, yaw), math.min(right, yaw), math.max(peeks, skull(body, 0.85, -0.66)[2])
	end
	t.check(crouched < standing - 1.15, ("agachado a cabeça só desce de %.1f para %.1f"):format(standing, crouched))
	t.check(peeks > crouched + 0.25 and left > 14 and right < -14, ("na espiada olha de %.0f a %.0f graus"):format(right, left))
	local jump = 0
	for i = 0, 20 do
		local body = solve(sample("Scare", 0.5 * i / 20))
		jump = math.max(jump, math.min((sole(body, "Right")), (sole(body, "Left"))))
	end
	t.check(jump > 0.8, ("para cair atrás do balde ele só pula %.2f"):format(jump))

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for kind in KINDS do
		local clip = clipOf(kind)
		for i = 2, #clip.Keys do
			local from, to = clip.Keys[i - 1].T, clip.Keys[i].T
			local walked: { [string]: number }, last, start = {}, nil :: any, nil :: any
			for step = 0, 8 do
				local now = sample(kind, from + (to - from) * step / 8)
				for joint, v in last or {} do
					walked[joint] = (walked[joint] or 0) + (gap({ [joint] = v }, { [joint] = now[joint] }, { [joint] = true }))
				end
				last = now
				start = start or now
			end
			for joint, sum in walked do
				local straight = gap({ [joint] = start[joint] }, { [joint] = last[joint] }, { [joint] = true })
				t.check(sum < 1.35 * straight + 35, ("%s em %.2f: %s anda %.0f graus para chegar a %.0f"):format(kind, from, joint, sum, straight))
			end
		end
	end
end
