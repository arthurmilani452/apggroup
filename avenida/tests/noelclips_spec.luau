--[[
	O Ladrão Noel vivo (Config.NoelLook, Shared/NoelClips): a ficha (a estátua que ele troca, e o segundo em que o presente chega na mão da pessoa), os três clipes, os pés
	no chão, o laço e as emendas; o começo e o fim de tudo na pose da estátua, porque ele entra no lugar dela na frente de todo mundo; uma barba só e um presente só a cada
	instante; e a história: o presente no ouvido, a risada, a barba que cai (alguém viu?) e volta na mão dele, o saco que pula sozinho e leva duas cotoveladas; o aceno com o
	saco escorregando; e o presente que sai do saco e é entregue com uma reverência.
	O modelo de verdade nessas poses, ao lado da estátua, é o test_noel.py; quem troca um pelo outro e toca é o Clerks (clerks_spec).
]]

-- tipo = { duração mínima, máxima, repete?, quadros no máximo }
local KINDS = { Idle = { 9, 11, true, 100 }, Greet = { 1.6, 2.2, false, 38 }, Give = { 1.4, 1.8, false, 36 } }
-- a estátua (art/blender/Natal.py, ladrao): o meio da luva do presente e o da que segura a corda, em studs a partir do pé dela. NEAR = quanto o dele pode ficar longe
local STATUE = { Right = { 1.14, 1.8, -1.14 }, Left = { -1.05, 2.58, -0.84 } }
local NEAR = 0.32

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
	local NoelClips = t.require("ReplicatedStorage/Shared/NoelClips")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local LOOK = Config.NoelLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 1, "Papai Noel só tem um")
	local person = LOOK.People[1]
	for field, want in { Id = "Noel", Kind = "Noel", Name = "Ladrão Noel", Model = "NoeLadrao" } do
		t.eq(person[field], want, field)
	end
	t.check(Config.Models.NoeLadrao ~= nil and ModelNames.ServerOnly("NoeLadrao"), "NoeLadrao fora do Config.Models, ou indo para as telas")
	t.check(#person.Twin == 2 and person.Twin[1] == "Natal" and person.Twin[2] == "LadraoNoel" and Config.Models.LadraoNoel ~= nil, "a estátua que ele troca")
	t.check(person.Spot == nil and person.Place == nil, "o lugar dele é o da estátua (Config.Natal.GiverAt)")
	t.check(person.Tool == nil and person.Swing == nil and person.Angry == nil and person.Hat == nil, "não bate em ninguém nem perde o gorro")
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
	NoelClips.Register(BodyClips.Clips, LOOK)
	local function clipOf(kind: string): any
		return BodyClips.Clips[NoelClips.Name(person.Id, kind)]
	end
	for kind in NoelClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
		t.check(clipOf(kind).Make ~= nil, kind .. ": faz as contas logo na entrada do jogo")
		ClipRig.Warm(clipOf(kind))
	end
	t.eq(NoelClips.Rate(person, "Idle", 20), 1, "aqui ninguém anda")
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
	local function at(kind: string, seconds: number): { [string]: CF }
		return solve(sample(kind, seconds))
	end
	-- a sola de uma bota: a altura do ponto mais baixo dela, e onde está o bico (x, z)
	local function sole(body: { [string]: CF }, foot: string): (number, number, number)
		local k, low = if foot == "Right" then 1 else -1, math.huge
		for _, x in { 0.15, 0.4, 0.65 } do
			for _, d in { -0.46, -0.2, 0, 0.29 } do
				low = math.min(low, point(body[foot .. "Foot"], { x * k * side, 0, d * side })[2])
			end
		end
		local toe = point(body[foot .. "Foot"], { 0.4 * k * side, 0, -0.48 * side })
		return low, toe[1], toe[3]
	end
	local function palm(body: { [string]: CF }, hand: string): V
		return point(body[hand .. "Hand"], { (if hand == "Right" then 0.97 else -0.97) * side, 1.65 * up, 0 })
	end
	local function elbow(body: { [string]: CF }, hand: string): V
		return point(body[hand .. "LowerArm"], { (if hand == "Right" then 0.89 else -0.89) * side, 2.52 * up, 0 })
	end
	local function skull(body: { [string]: CF }, x: number, y: number, z: number): V -- na cabeça dele (y a partir do pescoço, no crânio padrão)
		return point(body.Head, { x * person.Head, 3.4 * up + y * person.Head, z * person.Head })
	end
	local function own(cf: CF, q: V): V -- um ponto no quadro daquele membro
		local d, r = { q[1] - cf.o[1], q[2] - cf.o[2], q[3] - cf.o[3] }, cf.r
		return { r[1] * d[1] + r[4] * d[2] + r[7] * d[3], r[2] * d[1] + r[5] * d[2] + r[8] * d[3], r[3] * d[1] + r[6] * d[2] + r[9] * d[3] }
	end
	local function look(cf: CF): (number, number) -- para onde aquele membro olha: { graus para a esquerda dele, graus para cima }
		local v = rotate(cf.r, { 0, 0, -1 })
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

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, fica no chão e emenda
	for kind, rule in KINDS do
		local name, clip = "NoeNoel" .. kind, clipOf(kind)
		t.eq(NoelClips.Name(person.Id, kind), name, "o nome do clipe")
		t.check(NoelClips.Kinds[kind] and clip ~= nil, "falta o clipe " .. name)
		t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
		t.eq(clip.Looped, rule[3], name .. ": repete?")
		t.check(#clip.Keys >= 12 and #clip.Keys <= rule[4], ("%s tem %d quadros"):format(name, #clip.Keys))
		local home = at("Idle", 0)
		local _, x0, z0 = sole(home, "Right")
		for i = 0, 260 do
			local when = clip.Length * i / 260
			local pose = sample(kind, when)
			for joint, v in pose do
				t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
				for k, n in v do
					t.check(n == n and math.abs(n) < 200, name .. ": número estranho em " .. joint)
					t.check(k < 4 or joint == "Root" or math.abs(n) < 1e-6, ("%s: %s sai do lugar, e no jogo só a raiz anda"):format(name, joint))
				end
			end
			local body = solve(pose)
			local right, x, z = sole(body, "Right")
			local left = sole(body, "Left")
			t.check(right > -0.06 and left > -0.06 and right < 0.04 and left < 0.04, ("%s em %.2f: as solas a %.2f e %.2f do chão"):format(name, when, right, left))
			-- a bota do lado do presente não sai do lugar (só no Give ele gira o corpo, e ela gira junto)
			t.check(kind == "Give" or (math.abs(x - x0) < 0.05 and math.abs(z - z0) < 0.05), ("%s em %.2f: a bota patina"):format(name, when))
			t.check(palm(body, "Right")[2] > 1.2 and palm(body, "Left")[2] > 1.6, ("%s em %.2f: a mão caiu"):format(name, when))
			t.check(math.abs(body.LowerTorso.o[1]) < 0.6 and math.abs(body.LowerTorso.o[3]) < 0.6, name .. ": ele sai do lugar da estátua")
		end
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
	t.check(p("Idle") < p("Greet") and p("Greet") <= p("Give"), "a ordem dos clipes")

	---------------------------------------------------------------- a pose da estátua: o primeiro quadro da mania, e o começo e o fim de tudo (a troca e as emendas não pulam)
	local statue = at("Idle", 0)
	for hand, want in STATUE do
		-- (a luva da estátua é uma bola: o meio dela fica no meio da mão, um pouco à frente do punho)
		local d = far(palm(statue, hand), want)
		t.check(d < NEAR, ("%s: a mão fica a %.2f da mão da estátua"):format(hand, d))
	end
	for _, limb in { "LowerTorso", "UpperTorso", "Head" } do
		local yaw, tilt = look(statue[limb])
		t.check(math.abs(yaw) < 0.5 and math.abs(tilt) < 0.5, ("%s: a estátua olha reto para a frente (%.1f, %.1f)"):format(limb, yaw, tilt))
	end
	-- o que está aceso naquele instante, em ordem
	local function lit(kind: string, when: number): string
		local on = {}
		for _, prop in person.Props do
			if prop.Kind == kind and prop.From <= when and when < prop.To then
				table.insert(on, prop.Label)
			end
		end
		table.sort(on)
		return table.concat(on, " ")
	end
	t.eq(lit("Idle", 0), "HandRFita HandRPresente HeadBarba", "a estátua tem a barba no lugar e o presente na mão, e mais nada")
	for kind in KINDS do
		for _, when in { 0, clipOf(kind).Length - 1e-5 } do
			local wide, joint = gap(sample("Idle", 0), sample(kind, when))
			t.check(wide < 9, ("%s em %.1f: %s está a %.0f graus da pose da estátua"):format(kind, when, joint, wide))
			local a, b = sample("Idle", 0).Root, sample(kind, when).Root
			for k = 4, 6 do
				t.check(math.abs((a[k] or 0) - (b[k] or 0)) < 0.06, kind .. ": o corpo pula na emenda")
			end
			t.eq(lit(kind, when), lit("Idle", 0), ("%s em %.1f: a mão ou a barba trocam na emenda"):format(kind, when))
		end
	end

	---------------------------------------------------------------- as peças de momento e os sons caem dentro do clipe; uma barba e um presente de cada vez
	local rows: { [string]: { any } } = {}
	for _, prop in person.Props do
		local clip = clipOf(prop.Kind)
		t.check(clip ~= nil and prop.From >= 0 and prop.From < prop.To, ("%s em %s de %.2f a %.2f"):format(prop.Label, prop.Kind, prop.From, prop.To))
		t.check(prop.From < clip.Length and (prop.To <= clip.Length or prop.To == 99), ("%s: ou acaba dentro do %s, ou vai até o fim (99)"):format(prop.Label, prop.Kind))
		t.check(PedRig.Limb(prop.Label) ~= nil, prop.Label .. " não diz o membro")
		t.check(prop.Label ~= person.Scream, "a boca não pode sumir")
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
	for kind in KINDS do
		local clip = clipOf(kind)
		for i = 0, 400 do
			local on = lit(kind, (clip.Length - 1e-5) * i / 400)
			local beard = (if on:find("HeadBarba$") or on:find("HeadBarba ") then 1 else 0) + (if on:find("HeadBarbaCaida") then 1 else 0)
			t.eq(beard, 1, ("%s em %.2f: barbas na cara"):format(kind, clip.Length * i / 400))
			t.eq(on:find("HandRPresente") ~= nil, on:find("HandRFita") ~= nil, "a fita sem o presente")
			t.check(not (on:find("HeadBarbaCaida") and on:find("HeadPisca")), "com a barba no queixo o olho está arregalado, não fechado")
		end
	end
	local laughs = {}
	for _, beat in person.Beats do
		local clip = clipOf(beat.Kind)
		t.check(clip ~= nil and beat.At >= 0 and beat.At < clip.Length, ("o momento de %.2f em %s"):format(beat.At, beat.Kind))
		t.check((beat.Sound ~= nil) ~= (beat.Puff ~= nil), "o momento é um som ou uma poeirinha")
		if beat.Sound then
			t.check(Config.Sounds[beat.Sound] ~= nil, "o som " .. beat.Sound .. " não existe")
			t.check(beat.Volume > 0 and beat.Volume <= 0.2 and beat.Speed > 0.4 and beat.Speed < 2.5, "ele fica na praça o tempo todo: nada alto")
			if beat.Sound == "RivalRi3" then
				t.check(beat.Speed >= 0.75 and beat.Speed <= 0.85, "o ho ho ho é a risada tocada mais devagar")
				laughs[beat.Kind] = (laughs[beat.Kind] or 0) + 1
			end
		else
			t.check(beat.Puff == "RightHand" or beat.Puff == "LeftHand", "a poeirinha sai da mão (a que sai do meio da cabeça fica dentro dela, e ninguém vê)")
			t.check(beat.Kind ~= "Idle", "na mania, que se repete o dia inteiro, nada de poeira")
		end
	end
	t.check(laughs.Idle == 1 and laughs.Greet == 1 and laughs.Give == nil, "uma risada por volta e uma no aceno")
	local function when(label: string, kind: string, grow: boolean?): (number, number) -- a primeira vez daquela peça naquele clipe
		local from, to = math.huge, 0
		for _, prop in person.Props do
			if prop.Label == label and prop.Kind == kind and (prop.Grow == true) == (grow == true) and prop.From < from and prop.From > 0 then
				from, to = prop.From, prop.To
			end
		end
		return from, to
	end
	local function beat(kind: string, sound: string): number
		for _, b in person.Beats do
			if b.Kind == kind and (b.Sound or b.Puff) == sound then
				return b.At
			end
		end
		return -1
	end

	---------------------------------------------------------------- a mania, na ordem: o ouvido, a risada, a barba, o saco
	local laugh, falls = when("HeadPisca", "Idle")
	local drop, back = when("HeadBarbaCaida", "Idle")
	t.check(math.abs(falls - drop) < 1e-6, "de tanto rir é que a barba cai")
	t.check(math.abs(beat("Idle", "RivalRi3") - laugh) < 0.1, "a risada toca quando ele ri")
	local ear = math.huge
	for i = 0, 60 do
		local body = at("Idle", laugh * i / 60)
		ear = math.min(ear, far(palm(body, "Right"), skull(body, 0.75, 0.75, 0)))
	end
	t.check(ear < 0.75, ("o presente só chega a %.2f do ouvido"):format(ear))
	-- o balanço no ouvido: a mão sobe e desce
	local moves, going, before = 0, 0, nil :: number?
	for i = 0, 60 do
		local y = palm(at("Idle", 0.95 + 0.85 * i / 60), "Right")[2]
		if before and math.abs(y - before) > 5e-4 then
			local way = if y > before then 1 else -1
			moves += if way ~= going then 1 else 0
			going = way
		end
		before = y
	end
	t.check(moves >= 5, ("no ouvido o presente balança %d vezes"):format(moves))
	-- os três "ho": a barriga e os ombros sobem três vezes
	local function bumps(kind: string, from: number, to: number): number
		local count, rising, y0 = 0, false, nil :: number?
		for i = 0, 120 do
			local y = point(at(kind, from + (to - from) * i / 120).UpperTorso, { 0, 3.1 * up, 0 })[2]
			if y0 and math.abs(y - y0) > 1e-3 then
				count += if y > y0 and not rising then 1 else 0
				rising = y > y0
			end
			y0 = y
		end
		return count
	end
	t.eq(bumps("Idle", laugh, falls), 3, "ho, ho, ho (na mania)")
	-- a barba caiu: olha para os dois lados, e quem a puxa de volta é a mão do saco
	local left, right = 0, 0
	for i = 0, 60 do
		local yaw = look(at("Idle", drop + (back - drop) * i / 60).Head)
		left, right = math.max(left, yaw), math.min(right, yaw)
	end
	t.check(left > 32 and right < -32, ("alguém viu? (olha de %.0f a %.0f graus)"):format(right, left))
	local grab = far(palm(at("Idle", back), "Left"), skull(at("Idle", back), -0.45, 0.2, -0.7))
	t.check(grab < 0.45, ("quando a barba volta, a mão está a %.2f dela"):format(grab))
	t.check(palm(at("Idle", back + 0.12), "Left")[2] > palm(at("Idle", back - 0.14), "Left")[2] + 0.35, "a mão puxa a barba para cima")
	-- o saco pula sozinho (ele vai com o quadril; o corpo, com o tronco), alguém empurra de dentro, e ele responde
	local kick = beat("Idle", "Boing")
	local lump = when("HipCalombo", "Idle", true)
	t.check(math.abs(lump - kick) < 0.1 and kick > back + 1, "o saco pula, faz o póim e o calombo aparece na mesma hora, depois de um respiro")
	local function sack(kind: string, seconds: number): number -- quanto o saco está girado para cima, contra o tronco (graus)
		local body = at(kind, seconds)
		return (select(2, look(body.UpperTorso))) - (select(2, look(body.LowerTorso)))
	end
	local leaps, jabs, over = 0, 0, 0
	for i = 0, 60 do
		leaps = math.max(leaps, sack("Idle", kick + 0.4 * i / 60))
	end
	t.check(leaps > 8, ("sozinho o saco só pula %.0f graus"):format(leaps))
	local eyes, shut = when("HipBicho", "Idle")
	t.check(eyes > kick and shut > eyes + 0.5, "os olhos aparecem na boca do saco depois do pulo")
	local out = false
	for i = 0, 120 do
		local body = at("Idle", kick + 0.4 + 1.2 * i / 120)
		over = math.max(over, (look(body.Head)))
		local z = elbow(body, "Left")[3]
		if not out and z > 0.02 then
			jabs, out = jabs + 1, true
		elseif out and z < -0.2 then
			out = false
		end
	end
	t.check(over > 40, ("por cima do ombro ele só olha %.0f graus"):format(over))
	t.eq(jabs, 2, "as cotoveladas no saco")
	for _, s in { 6, 8.6, 9.6 } do
		local wide, joint = gap(sample("Idle", 0), sample("Idle", s))
		t.check(wide < 12, ("em %.1f falta o respiro na pose da estátua: %s a %.0f graus"):format(s, joint, wide))
	end

	---------------------------------------------------------------- o aceno: a mão lá em cima, larga, e o saco que escorrega e volta na quadrilada
	local high, widest, narrow, swings, sway, x1 = 0, 0, math.huge, 0, 0, nil :: number?
	local slipped, thrown, hips = 0, 0, 0
	for i = 0, 160 do
		local s = 0.24 + 1.4 * i / 160
		local body = at("Greet", s)
		local hand = palm(body, "Left")
		high, widest, narrow = math.max(high, hand[2]), math.max(widest, -hand[1]), math.min(narrow, -hand[1])
		t.check(hand[2] > 2.4, ("em %.2f a mão do aceno desceu para %.1f"):format(s, hand[2]))
		if x1 and math.abs(hand[1] - x1) > 1e-3 then
			local way = if hand[1] > x1 then 1 else -1
			swings += if way ~= sway then 1 else 0
			sway = way
		end
		x1 = hand[1]
		local turned = sack("Greet", s)
		if s < 0.66 then
			slipped = math.min(slipped, turned)
		else
			thrown = math.max(thrown, turned)
			hips = math.min(hips, (sample("Greet", s).Root[4] or 0))
		end
	end
	t.check(high > 3 and widest > 1.6 and widest - narrow > 0.45, ("o aceno vai até %.1f de altura e de %.2f a %.2f de lado"):format(high, narrow, widest))
	t.check(swings >= 6, ("a mão muda de rumo %d vezes: isso não é acenar"):format(swings))
	t.check(slipped < -8 and thrown > 10 and hips < -0.06, ("o saco escorrega %.0f graus e volta %.0f, com o quadril indo %.2f"):format(-slipped, thrown, -hips))
	local ho, done = when("HeadPisca", "Greet")
	t.check(math.abs(beat("Greet", "RivalRi3") - ho) < 0.1 and bumps("Greet", ho, done + 0.2) >= 3, "ho, ho, ho (no aceno)")

	---------------------------------------------------------------- o presente do dia: a mão some no saco, o presente cresce ao sair, e em Hand ele está na mão da pessoa
	local hand = person.Hand
	local gone, grows = math.huge, 0
	for _, prop in person.Props do
		if prop.Kind == "Give" and prop.Label == "HandRPresente" then
			gone = math.min(gone, prop.To)
			if prop.Grow and prop.From < hand then
				grows = prop.From
			end
			t.check(prop.Grow or prop.To <= hand + 1e-6 or prop.From > hand + 0.3, "em Hand o presente some da mão dele, e a mão fica vazia um instante")
		end
	end
	t.check(lit("Give", hand - 0.01):find("HandRPresente") ~= nil and lit("Give", hand + 0.01):find("HandRPresente") == nil, "em Hand o presente muda de mão")
	t.check(gone < grows - 0.25, "entre guardar um presente e tirar o outro ele remexe no saco")
	t.check(math.abs(beat("Give", "GiftPum") - grows) < 0.25 and math.abs(beat("Give", "RightHand") - hand) < 1e-6, "o som de sair do saco e a poeirinha de entregar")
	local rummage, deep = 0, 0
	for i = 0, 40 do
		local s = gone + (grows - gone) * i / 40
		local body = at("Give", s)
		local q = own(body.LowerTorso, palm(body, "Right"))
		deep = math.max(deep, q[3])
		rummage = math.max(rummage, math.abs(sack("Give", s)))
		if s > gone + 0.02 then
			t.check(q[3] > 0.35, ("em %.2f a mão não está no saco (%.2f para trás do quadril)"):format(s, q[3]))
			t.check(math.abs((look(body.Head))) < 20, "de costas para quem espera")
		end
	end
	t.check(rummage > 4, "o saco não mexe enquanto ele remexe")
	local body = at("Give", hand)
	local gives = palm(body, "Right")
	t.check(gives[3] < -1.25 and math.abs(gives[1]) < 0.95 and gives[2] > 1.6 and gives[2] < 2.1, ("entrega em (%.2f, %.2f, %.2f)"):format(gives[1], gives[2], gives[3]))
	t.check(select(2, look(body.UpperTorso)) < -20 and select(2, look(at("Give", hand + 0.12).Head)) < -15, "e a reverência?")
	t.check(select(2, look(at("Give", hand - 0.12).Head)) > -10, "antes de entregar ele olha para a pessoa")

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for kind in KINDS do
		local clip = clipOf(kind)
		for i = 2, #clip.Keys do
			local from, to = clip.Keys[i - 1].T, clip.Keys[i].T
			local walked: { [string]: number }, prior, start = {}, nil :: any, nil :: any
			for step = 0, 8 do
				local now = sample(kind, from + (to - from) * step / 8)
				for joint, v in prior or {} do
					walked[joint] = (walked[joint] or 0) + (gap({ [joint] = v }, { [joint] = now[joint] }, { [joint] = true }))
				end
				prior = now
				start = start or now
			end
			for joint, sum in walked do
				local straight = gap({ [joint] = start[joint] }, { [joint] = prior[joint] }, { [joint] = true })
				t.check(sum < 1.35 * straight + 35, ("%s em %.2f: %s anda %.0f graus para chegar a %.0f"):format(kind, from, joint, sum, straight))
			end
		end
	end
end
