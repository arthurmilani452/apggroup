--[[
	Os atendentes das lojas pequenas (Config.ClerkLook, Shared/ClerkClips e ClerkClipsNew): a ficha (cada um na sua loja, em cima do pé, a peça de momento e o som dentro do
	clipe), nenhuma loja pequena sem o dela, todo jeito existe para todos e só faz as contas quando a tela pede, o laço emenda, uma cena emenda na outra (susto, esconderijo, espiada, volta), o pé
	não sai do lugar, a cabeça some atrás do balcão e o olho aparece por cima na espiada, e a mania de um não é a do outro.
	Os modelos do Blender são conferidos no test_atendentes_balcao.py, que mede também cada ponto deles nas poses daqui; quem põe na loja e toca é o Clerks (clerks_spec).
]]

-- tipo = { duração mínima, máxima, repete?, quadros no máximo }
local KINDS = {
	Idle = { 6, 8, true, 91 }, Greet = { 1.2, 1.6, false, 31 }, Scare = { 0.5, 0.5, false, 31 }, Hide = { 0.8, 1.2, true, 31 }, Peek = { 2.2, 2.2, false, 31 },
	Rise = { 0.9, 0.9, false, 31 },
}
local PEOPLE = { -- os cinco de sempre e os das seis lojas que vieram depois
	"Padaria", "Sorveteria", "Brinquedos", "Arcade", "Relojoaria", "PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio",
}
local COUNTER, HALF = 3.1, 4 -- o balcão pequeno: até onde ele tapa e metade da largura (studs)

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
	local ClerkClips = t.require("ReplicatedStorage/Shared/ClerkClips")
	local ClipRig = t.require("ReplicatedStorage/Shared/ClipRig")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local LOOK = Config.ClerkLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, #PEOPLE, "um atendente por loja pequena com balcão")
	-- loja nova sem atendente: o balcão fica vazio e, no alarme, um pedestre qualquer sobe em engradados (achado mundo-4 da revisão de 28/12)
	local behind: { [string]: boolean } = {}
	for _, person in LOOK.People do
		behind[person.Kind] = true
	end
	for _, spot in t.require("ReplicatedStorage/Shared/SmallLootSpots") :: { any } do
		t.check(behind[spot.ShopId], spot.ShopId .. ": loja pequena sem ninguém no balcão (falta a ficha no Config.ClerkLook)")
	end
	for i, id in PEOPLE do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem deles é contrato")
		t.eq(person.Kind, id, id .. ": a loja dele")
		t.check((Config.SmallShops :: any)[id] ~= nil, id .. ": essa loja não existe")
		t.eq(person.Model, "Atd" .. id, "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Tool == nil and person.Swing == nil and person.Angry == nil and person.Hat == nil, id .. ": atendente não bate em ninguém nem perde o chapéu")
		t.check(person.Eyes == true and #person.Wink == 2 and type(person.Scream) == "string", id .. ": falta uma cara")
		for _, label in { person.Wink[1], person.Wink[2], person.Scream } do
			t.check(PedRig.Limb(label) == "Head", id .. ": " .. label .. " não é da cabeça")
		end
		-- atrás do balcão, inteiro na largura dele (o ombro também), e nunca mais alto do que um banquinho
		local spot = person.Spot
		t.check(math.abs(spot.U) + 0.8 * person.Scale[2] < HALF + 0.1, ("%s: o ombro sai pelo lado do balcão (%.1f)"):format(id, spot.U))
		t.check(math.abs(spot.U) > 2, id .. ": fica atrás da caixa registradora")
		t.check(spot.Back == 1.6 and spot.Up >= 0 and spot.Up <= 1, id .. ": o lugar dele")
		local limbs = 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(piece.color ~= nil, id .. ": " .. piece.limb .. " sem cor")
				limbs += 1
			end
		end
		t.eq(limbs, 15, id .. ": as 15 peças do corpo")
	end
	t.eq(PedRig.Limb("RootBanco"), "HumanoidRootPart", "o que fica parado no chão vai na peça que não se mexe")

	---------------------------------------------------------------- as contas do corpo
	ClerkClips.Register(BodyClips.Clips, LOOK)
	local function clipOf(person: any, kind: string): any
		return BodyClips.Clips[ClerkClips.Name(person.Id, kind)]
	end
	for _, person in LOOK.People do
		for kind in ClerkClips.Kinds do
			local clip = clipOf(person, kind)
			t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
			t.check(clip.Make ~= nil, person.Id .. kind .. ": faz as contas logo na entrada do jogo")
			ClipRig.Warm(clip)
		end
		t.eq(ClerkClips.Rate(person, "Idle", 20), 1, "aqui ninguém anda")
	end
	-- onde fica cada membro na pose: o giro e o deslocamento do boneco em pé, como no BodyAnim: só a raiz anda, e o tanto dela é do boneco padrão
	local function solve(person: any, pose: any): { [string]: CF }
		local up, side = person.Scale[1], person.Scale[2]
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
	local function sample(clip: any, seconds: number): any
		return BodyClips.Sample(clip, math.min(seconds, clip.Length - 1e-5), {})
	end
	-- a sola de um pé: a altura do ponto mais baixo dela, e onde está a ponta do pé (x, z)
	local function sole(person: any, body: { [string]: CF }, side: string): (number, number, number)
		local k, wide = if side == "Right" then 1 else -1, person.Scale[2]
		local low = math.huge
		for _, x in { 0.2, 0.39, 0.58 } do
			for _, d in { -0.66, -0.4, 0, 0.36 } do
				low = math.min(low, point(body[side .. "Foot"], { x * k * wide, 0, d * wide })[2])
			end
		end
		local toe = point(body[side .. "Foot"], { 0.39 * k * wide, 0, -0.66 * wide })
		return low, toe[1], toe[3]
	end
	local function palm(person: any, body: { [string]: CF }, side: string): V
		return point(body[side .. "Hand"], { (if side == "Right" then 0.99 else -0.99) * person.Scale[2], 1.66 * person.Scale[1], 0 })
	end
	-- na cabeça dele (y a partir do pescoço, no boneco padrão): o alto do crânio e o meio dos olhos
	local function skull(person: any, body: { [string]: CF }, y: number, z: number): V
		return point(body.Head, { 0, 3.4 * person.Scale[1] + y * person.Head, z * person.Head })
	end
	local function crown(person: any, body: { [string]: CF }): number -- o ponto mais alto da cabeça, tombada ou não
		return skull(person, body, 0.8, 0)[2] + 0.75 * person.Head
	end
	-- a maior diferença de giro entre duas poses, e em que junta (graus); only = só estas juntas
	local function gap(a: any, b: any, only: { [string]: boolean }?): (number, string)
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

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda, não afunda e não sai do lugar
	for _, person in LOOK.People do
		for kind, rule in KINDS do
			local name = ClerkClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.eq(name, "Atd" .. person.Id .. kind, "o nome do clipe")
			t.check(ClerkClips.Kinds[kind] and clip ~= nil, "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			t.check(#clip.Keys >= 12 and #clip.Keys <= rule[4], ("%s tem %d quadros"):format(name, #clip.Keys))
			local lowest, palms = math.huge, math.huge
			local feet: { [string]: V }, slid = {}, 0
			for i = 0, 120 do
				local pose = sample(clip, clip.Length * i / 120)
				for joint, v in pose do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for k, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
						t.check(k < 4 or joint == "Root" or math.abs(n) < 1e-6, ("%s: %s sai do lugar, e no jogo só a raiz anda"):format(name, joint))
					end
				end
				local body = solve(person, pose)
				for _, side in { "Right", "Left" } do
					local low, x, z = sole(person, body, side)
					lowest = math.min(lowest, low)
					palms = math.min(palms, palm(person, body, side)[2])
					local home = feet[side] or { x, z }
					feet[side] = home
					slid = math.max(slid, math.abs(x - home[1]), math.abs(z - home[2]))
				end
			end
			t.check(lowest > -0.07 and lowest < 0.05, ("%s: a sola fica a %.2f do chão"):format(name, lowest))
			t.check(slid < 0.2, ("%s: o pé sai %.2f do lugar"):format(name, slid))
			t.check(palms > 0.12, ("%s: a mão entra no chão (%.2f)"):format(name, palms))
			if clip.Looped then
				local a, b = sample(clip, 0), sample(clip, clip.Length - 1e-4)
				for joint, v in a do
					for k, n in v do
						t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
					end
				end
			end
		end
		-- quem manda em quem: tudo por cima da mania, e o susto por cima de tudo
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Greet") and p("Greet") < p("Scare") and p("Hide") < p("Scare"), person.Id .. ": a ordem dos clipes")
	end

	---------------------------------------------------------------- uma cena emenda na outra, na ordem em que a tela toca (Shared/CounterRules)
	for _, person in LOOK.People do
		local function join(from: string, atEnd: boolean, to: string, toEnd: boolean)
			local one, two = clipOf(person, from), clipOf(person, to)
			local a, b = sample(one, if atEnd then one.Length else 0), sample(two, if toEnd then two.Length else 0)
			local far, joint = gap(a, b)
			t.check(far < 9, ("%s: de %s para %s, %s pula %.0f graus"):format(person.Id, from, to, joint, far))
			for k = 4, 6 do
				t.check(math.abs((a.Root[k] or 0) - (b.Root[k] or 0)) < 0.06, ("%s: de %s para %s o corpo pula %.2f"):format(person.Id, from, to, math.abs((a.Root[k] or 0) - (b.Root[k] or 0))))
			end
		end
		join("Idle", false, "Greet", false)
		join("Greet", true, "Idle", false)
		join("Scare", true, "Hide", false)
		join("Hide", false, "Peek", false)
		join("Peek", true, "Hide", false)
		join("Hide", false, "Rise", false)
		join("Rise", true, "Idle", false)
	end

	---------------------------------------------------------------- o balcão: some atrás dele no Hide; na espiada, o olho (o do fantoche, no Tio Pipo) passa por cima
	for _, person in LOOK.People do
		local id, up = person.Id, person.Spot.Up
		local stands = crown(person, solve(person, sample(clipOf(person, "Idle"), 0)))
		local high, still, before = -math.huge, true, nil :: any
		for i = 0, 12 do
			local pose = table.clone(sample(clipOf(person, "Hide"), clipOf(person, "Hide").Length * i / 12))
			local body = solve(person, pose)
			high = math.max(high, crown(person, body))
			-- as mãos na cabeça
			local middle = skull(person, body, 0.8, 0)
			for _, side in { "Right", "Left" } do
				local h = palm(person, body, side)
				local far = math.sqrt((h[1] - middle[1]) ^ 2 + (h[2] - middle[2]) ^ 2 + (h[3] - middle[3]) ^ 2)
				t.check(far < 1.35 * person.Head, ("%s: escondido, a mão %s fica a %.1f da cabeça"):format(id, side, far))
			end
			still = still and (before == nil or gap(pose, before) < 0.6)
			before = pose
		end
		t.check(not still, id .. ": escondido feito estátua")
		t.check(high < stands - 2.2 and high < 3.95, ("%s: escondido, o alto da cabeça só desce de %.1f para %.1f"):format(id, stands, high))
		local peek = clipOf(person, "Peek")
		local best, top, left, right = -math.huge, -math.huge, 0, 0
		for i = 0, 40 do
			local pose = sample(peek, peek.Length * i / 40)
			local body = solve(person, pose)
			local eye = if id == "Brinquedos" then palm(person, body, "Left")[2] else skull(person, body, 0.85, -0.66)[2]
			if eye > best then
				best = eye
			end
			top = math.max(top, crown(person, body))
			local look = rotate(body[if id == "Brinquedos" then "LeftHand" else "Head"].r, { 0, 0, -1 })
			if eye + up > COUNTER + 0.2 then
				local yaw = math.deg(math.atan2(-look[1], -look[3]))
				left, right = math.max(left, yaw), math.min(right, yaw)
			end
		end
		t.check(best + up > COUNTER + 0.5, ("%s: na espiada o olho só chega a %.1f, e o balcão tem %.1f"):format(id, best + up, COUNTER))
		t.check(top < stands - 0.6, ("%s: na espiada ele levanta inteiro (%.1f de %.1f)"):format(id, top, stands))
		t.check(id == "Brinquedos" or (left > 14 and right < -14), ("%s: na espiada olha só de %.0f a %.0f graus"):format(id, right, left))
		-- o susto é um pulo de mãos para o alto, e o levantar acaba do tamanho de sempre
		local scare = clipOf(person, "Scare")
		local jump, hands = -math.huge, -math.huge
		for i = 0, 20 do
			local body = solve(person, sample(scare, scare.Length * i / 20))
			jump = math.max(jump, math.min((sole(person, body, "Right")), (sole(person, body, "Left"))))
			hands = math.max(hands, math.min(palm(person, body, "Right")[2], palm(person, body, "Left")[2]))
		end
		t.check(jump > 0.2, ("%s: o susto só tira o pé %.2f do chão"):format(id, jump))
		t.check(hands > 3.4 * person.Scale[1] + 0.4, ("%s: no susto as mãos só chegam a %.1f"):format(id, hands))
	end

	---------------------------------------------------------------- a mania: a cara fica para quem entra, as mãos trabalham, e as peças de momento e os sons caem dentro do clipe
	for _, person in LOOK.People do
		local id, clip = person.Id, clipOf(person, "Idle")
		local first, busy, facing, moved = sample(clip, 0), 0, 0, 0
		for i = 0, 79 do
			local pose = sample(clip, clip.Length * i / 80)
			busy = math.max(busy, (gap(first, pose, { RightShoulder = true, LeftShoulder = true, RightElbow = true, LeftElbow = true })))
			moved = math.max(moved, (gap(first, pose, { Neck = true, Waist = true, Root = true })))
			local look = rotate(solve(person, pose).Head.r, { 0, 0, -1 })
			facing += if math.abs(math.deg(math.atan2(-look[1], -look[3]))) < 40 then 1 else 0
		end
		t.check(busy > 45, ("%s: cadê a mania? (%.0f graus)"):format(id, busy))
		t.check(moved > 10, ("%s: o corpo não acompanha (%.0f graus)"):format(id, moved))
		t.check(facing >= 76, ("%s: em %d de 80 instantes a cara está de lado para a loja"):format(id, 80 - facing))
		local rows: { [string]: { any } } = {}
		for _, prop in person.Props or {} do
			local own = clipOf(person, prop.Kind)
			t.check(own ~= nil and prop.From >= 0 and prop.From < prop.To and prop.To <= own.Length + 1e-6, ("%s: %s em %s de %.2f a %.2f"):format(id, prop.Label, prop.Kind, prop.From, prop.To))
			t.check(PedRig.Limb(prop.Label) ~= nil, id .. ": " .. prop.Label .. " não diz o membro")
			t.check(prop.Label ~= person.Scream, id .. ": a boca do susto não pode sumir")
			-- a mesma peça não aparece duas vezes ao mesmo tempo
			local key = prop.Label .. prop.Kind
			for _, other in rows[key] or {} do
				t.check(prop.From >= other.To - 1e-6 or prop.To <= other.From + 1e-6, ("%s: %s tem duas horas por cima uma da outra em %s"):format(id, prop.Label, prop.Kind))
			end
			rows[key] = rows[key] or {}
			table.insert(rows[key], prop)
			-- a que cresce fica do tamanho dela: não some no fim do crescer
			if prop.Grow then
				local stays = false
				for _, other in person.Props do
					stays = stays or (other.Label == prop.Label and other.Kind == prop.Kind and not other.Grow and math.abs(other.From - prop.To) < 1e-6)
				end
				t.check(stays, ("%s: %s cresce e some em %.2f"):format(id, prop.Label, prop.To))
			end
		end
		for _, beat in person.Beats or {} do
			local own = clipOf(person, beat.Kind)
			t.check(own ~= nil and beat.At >= 0 and beat.At < own.Length, ("%s: o momento de %.2f em %s"):format(id, beat.At, beat.Kind))
			t.check((beat.Sound ~= nil) ~= (beat.Puff ~= nil), id .. ": o momento é um som ou uma poeirinha")
			if beat.Sound then
				t.check(Config.Sounds[beat.Sound] ~= nil, id .. ": o som " .. beat.Sound .. " não existe")
				t.check(beat.Volume > 0 and beat.Volume <= 0.35 and beat.Speed > 0.4 and beat.Speed < 2.5, id .. ": som alto demais para uma mania que se repete")
				t.check(string.find(beat.Sound, "Glass") == nil, id .. ": vidro quebrando parece o alarme")
			else
				t.check(beat.Puff == "RightHand" or beat.Puff == "LeftHand", id .. ": a poeirinha sai da mão (a que sai do meio da cabeça fica dentro dela, e ninguém vê)")
			end
		end
	end

	---------------------------------------------------------------- nenhuma junta dá a volta entre dois quadros (a conta dos três giros se perde quando o braço abre)
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			for i = 2, #clip.Keys do
				local from, to = clip.Keys[i - 1].T, clip.Keys[i].T
				local walked: { [string]: number }, before, first = {}, nil :: any, nil :: any
				for step = 0, 8 do
					local now = table.clone(sample(clip, from + (to - from) * step / 8))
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
	for kind, least in { Idle = 45, Greet = 40, Scare = 12, Hide = 12, Peek = 12, Rise = 25 } do
		for i = 1, #LOOK.People do
			for k = i + 1, #LOOK.People do
				local one, two = LOOK.People[i], LOOK.People[k]
				local a, b = clipOf(one, kind), clipOf(two, kind)
				local sum = 0
				for step = 0, 15 do
					sum += (gap(sample(a, a.Length * step / 16), sample(b, b.Length * step / 16)))
				end
				t.check(sum / 16 > least, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, sum / 16))
			end
		end
	end
end
