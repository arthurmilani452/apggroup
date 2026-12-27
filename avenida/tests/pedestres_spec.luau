--[[
	O povo da rua (Config.PedestrianLook, Shared/PedRig, Shared/PedClips): quem anda em cada zona, o boneco (15 peças com as juntas do R15), a reserva em
	peças e o jeito de cada um se mexer. Os modelos do Blender são conferidos no test_pedestres.py.
]]

local SIDES = { "Shoulder", "Elbow", "Wrist", "Hip", "Knee", "Ankle" }
local FORMS = { Ball = true, Block = true, Cylinder = true, Roll = true }
local KINDS = { "Walk", "Idle", "Scare", "Flee" }

-- giro x, depois y, depois z, como as juntas do BodyAnim (CFrame.Angles)
local function turn(x: number, y: number, z: number): { number }
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
end

local function rotate(r: { number }, p: { number }): { number }
	return { r[1] * p[1] + r[2] * p[2] + r[3] * p[3], r[4] * p[1] + r[5] * p[2] + r[6] * p[3], r[7] * p[1] + r[8] * p[2] + r[9] * p[3] }
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local BodyClips = t.require("ReplicatedStorage/Shared/BodyClips")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedClips = t.require("ReplicatedStorage/Shared/PedClips")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local P, LOOK = Config.Pedestrians, Config.PedestrianLook

	---------------------------------------------------------------- a turma
	local ids, models, everywhere, clerks = {}, {}, 0, 0
	t.eq(#LOOK.People, P.Outfits, "uma pessoa por corpo")
	for _, person in LOOK.People do
		local id = person.Id
		t.check(not ids[id] and not models[person.Model], id .. " repetido")
		ids[id], models[person.Model] = true, true
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		if not person.Zones then
			everywhere += 1
		end
		if person.Clerk then
			clerks += 1
		end
		t.check(person.Scale[1] > 0.7 and person.Scale[1] < 1.25 and person.Scale[2] > 0.7 and person.Scale[2] < 1.25 and person.Head > 0.8 and person.Head < 1.2, id .. " do tamanho errado")
	end
	t.check(ModelNames.ServerOnly(LOOK.Body) and Config.Models[LOOK.Body] ~= nil, "o corpo de todos fora do Config.Models")
	t.eq(everywhere, 4, "4 andam em todas as zonas")
	t.check(clerks >= 4, "poucos atendentes")
	-- corpos de alturas diferentes
	local low, tall = math.huge, 0
	for _, person in LOOK.People do
		low, tall = math.min(low, person.Scale[1]), math.max(tall, person.Scale[1])
	end
	t.check(tall / low > 1.2, "todo mundo da mesma altura")

	-- toda zona tem gente para encher a rua sem repetir demais, e tem quem é só dela ou da vizinhança
	for zone = 0, Config.Map.ActiveZones do
		local pool = PedRig.Pool(LOOK, zone)
		t.check(#pool >= 5, "zona " .. zone .. " com pouca gente")
		local used: { [number]: number } = {}
		for k = 1, P.PerPlayer do
			local who = PedRig.Pick(LOOK, zone, (k * 5) % P.Outfits + 1, used)
			t.check(table.find(pool, who) ~= nil, "pessoa de outra zona")
			used[who] = (used[who] or 0) + 1
		end
		local all = 0
		for _, who in pool do
			all += PedRig.Often(LOOK, zone, who)
		end
		for _, who in pool do
			local share = P.PerPlayer * PedRig.Often(LOOK, zone, who) / all
			t.check((used[who] or 0) >= math.floor(share) and (used[who] or 0) <= math.ceil(share), "zona " .. zone .. ": gente repetida demais")
		end
		-- no Centro Financeiro quem mais se vê é gente de terno; nas outras zonas todo mundo aparece igual
		local suits = 0
		for who, count in used do
			suits += if LOOK.People[who].Id == "Executivo" then count else 0
		end
		t.check(if zone == 6 then suits * 2 >= P.PerPlayer - 2 else suits <= math.ceil(P.PerPlayer / #pool), ("zona %d: %d de terno"):format(zone, suits))
	end
	for zone, often in LOOK.Often do
		for id, times in often do
			local found = false
			for _, who in PedRig.Pool(LOOK, zone) do
				found = found or LOOK.People[who].Id == id
			end
			t.check(found and times > 1, id .. " não anda na zona " .. zone)
		end
	end

	---------------------------------------------------------------- o boneco
	local joints = PedRig.Joints(LOOK.Rig)
	t.eq(#joints, 15, "as 15 juntas do R15")
	local byName, known = {}, { HumanoidRootPart = true }
	for _, j in joints do
		t.check(known[j.parent] and not known[j.child], j.name .. " fora de ordem")
		known[j.child], byName[j.name] = true, j
	end
	for _, name in SIDES do
		local r, l = byName["Right" .. name], byName["Left" .. name]
		t.check(r and l and l.at[1] == -r.at[1] and l.at[2] == r.at[2] and l.child == (string.gsub(r.child, "Right", "Left")), name .. " sem espelho")
	end
	t.check(byName.Root and byName.Waist and byName.Neck, "falta junta do meio")
	for _, limb in PedRig.Limbs do
		t.check(known[limb], limb .. " não é peça do boneco")
	end
	for _, person in LOOK.People do
		local main, faces = {}, 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			t.check(known[piece.limb], piece.limb .. " não existe")
			if piece.main then
				t.check(not main[piece.limb], person.Id .. ": dois " .. piece.limb)
				main[piece.limb] = piece
				t.check(piece.color ~= nil, person.Id .. ": " .. piece.limb .. " sem cor")
			else
				t.check(main[piece.limb] ~= nil, person.Id .. ": " .. piece.piece .. " antes do membro")
				faces += if piece.limb == "Head" then 1 else 0
			end
			t.eq(piece.left, string.sub(piece.limb, 1, 4) == "Left", person.Id .. ": lado de " .. piece.limb)
		end
		for limb in known do
			t.check(limb == "HumanoidRootPart" or main[limb], person.Id .. " sem " .. limb)
		end
		t.check(faces >= 3, person.Id .. " sem cara")
		-- a reserva em peças
		t.check(#person.Extras >= 2 and #person.Extras <= 6, person.Id .. ": reserva vazia ou pesada")
		for _, row in person.Extras do
			local limb, rest = PedRig.Limb(row[1])
			t.check(limb ~= nil and rest ~= "", person.Id .. ": rótulo " .. row[1])
			t.check(FORMS[row[2]] and #row[3] == 3 and #row[4] == 3 and #row[5] == 3 and (row[6] == nil or #row[6] == 3), person.Id .. ": peça " .. row[1])
		end
		-- a cabeça cresce em volta do pescoço e o corpo, em volta do chão
		local _, y = PedRig.Place(LOOK, person, "Head", { 0, 3.4, 0 })
		t.check(math.abs(y - 3.4 * person.Scale[1]) < 1e-6, person.Id .. ": pescoço fora do lugar")
		local _, foot = PedRig.Place(LOOK, person, "RightFoot", { 0.39, 0, 0 })
		t.check(foot == 0, person.Id .. ": pé fora do chão")
	end
	t.eq(select(1, PedRig.Limb("HandRSacola")), "RightHand", "rótulo da mão")
	t.eq(PedRig.Limb("Xis"), nil, "rótulo que não existe")

	---------------------------------------------------------------- o jeito de cada um
	PedClips.Register(BodyClips.Clips, LOOK)
	-- a sola mais baixa dos dois pés na pose (o chão é 0)
	local function sole(pose: any): number
		local lowest = math.huge
		for _, side in { "Right", "Left" } do
			for _, corner in { { -0.2, -0.6 }, { 0.2, -0.6 }, { -0.2, 0.35 }, { 0.2, 0.35 } } do
				local p = { (if side == "Right" then 0.39 else -0.39) + corner[1], 0, corner[2] }
				for _, name in { side .. "Ankle", side .. "Knee", side .. "Hip", "Root" } do
					local at, v = byName[name].at, pose[name] or { 0, 0, 0 }
					local r = rotate(turn(v[1], v[2], v[3]), { p[1] - at[1], p[2] - at[2], p[3] - at[3] })
					p = { r[1] + at[1] + (v[4] or 0), r[2] + at[2] + (v[5] or 0), r[3] + at[3] + (v[6] or 0) }
				end
				lowest = math.min(lowest, p[2])
			end
		end
		return lowest
	end
	local shapes = {}
	for _, person in LOOK.People do
		for _, kind in KINDS do
			local name = PedClips.Name(person.Id, kind)
			local clip = BodyClips.Clips[name]
			t.check(clip ~= nil, "falta o clipe " .. name)
			t.eq(clip.Looped, kind ~= "Scare", name .. ": repete?")
			-- os quadros esperam alguém tocar, e sem o Cook: ninguém põe o povo da rua na fila do ClipCook, e o BodyAnim não o tocaria nunca
			t.check(clip.Make ~= nil and clip.Cook == nil, name .. ": quadros feitos cedo demais, ou só pela fila")
			for i = 0, 40 do
				local at = clip.Length * i / 40
				local pose = BodyClips.Sample(clip, if i == 40 then clip.Length - 1e-6 else at, {})
				for joint, v in pose do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for _, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho")
					end
				end
				local low = sole(pose)
				if kind == "Scare" then
					t.check(low > -0.1 and low < 1.6, ("%s: sola a %.2f"):format(name, low))
				else
					t.check(low > -0.1 and low < (if kind == "Flee" then 0.45 else 0.2), ("%s em %.2f s: sola a %.2f do chão"):format(name, at, low))
				end
			end
			if clip.Looped then -- o laço emenda
				local a, b = BodyClips.Sample(clip, 0, {}), BodyClips.Sample(clip, clip.Length - 1e-4, {})
				for joint, v in a do
					for k, n in v do
						t.check(math.abs(n - (b[joint][k] or 0)) < 0.06, name .. ": o laço dá um pulo em " .. joint)
					end
				end
			end
			-- ninguém anda, para ou foge igual a outro
			local key = {}
			for _, joint in { "Root", "Waist", "RightShoulder", "LeftShoulder", "RightHip" } do
				for _, n in (BodyClips.Sample(clip, clip.Length * 0.3, {})[joint] or {}) do
					table.insert(key, ("%.2f"):format(n))
				end
			end
			local shape = kind .. table.concat(key, " ")
			t.check(not shapes[shape], name .. " igual a " .. tostring(shapes[shape]))
			shapes[shape] = name
		end
		-- o pé acompanha o chão nas velocidades do jogo
		for _, v in { { "Walk", P.Speed[1] }, { "Walk", P.Speed[2] }, { "Flee", P.FleeSpeed } } do
			local rate = PedClips.Rate(person, v[1] :: string, v[2] :: number)
			t.check(rate >= 0.5 and rate <= 4.5, ("%s: %s a %.1f voltas por segundo"):format(person.Id, v[1] :: string, rate))
		end
		t.check(PedClips.Rate(person, "Walk", P.Speed[1]) <= PedClips.Rate(person, "Walk", P.Speed[2]), person.Id .. ": mais depressa, passo mais lento")
		t.eq(PedClips.Rate(person, "Idle", 0), 1, person.Id .. ": a mania tem o tempo dela")
		local wave = BodyClips.Clips[PedClips.Name(person.Id, "Wave")]
		t.check(wave ~= nil, person.Id .. " sem tchau")
		for joint in BodyClips.Sample(wave, wave.Length / 2, {}) do -- as pernas continuam andando
			t.check(joint == "Neck" or joint:match("Shoulder$") or joint:match("Elbow$") or joint:match("Wrist$"), person.Id .. ": o tchau mexe em " .. joint)
		end
	end
	-- a boca de quem fala sozinho: abre e fecha na mania, e o laço começa e acaba de boca fechada; quem não fala fica sempre igual
	for _, id in { "Executivo", "Vendedor", "DJ", "Madame", "Jardineiro", "Vo", "Entregador", "Estudante", "Craque", "Roqueiro", "Turista" } do
		local most, moves, last = 0, 0, 0
		for i = 0, 200 do
			local open = PedClips.Mouth(id, i / 200)
			t.check(open >= 0 and open <= 1, id .. ": boca fora do limite")
			moves += if open ~= last then 1 else 0
			most, last = math.max(most, open), open
		end
		t.check(most == 1 and moves >= 2 and moves <= 60, ("%s: a boca abre %.2f e muda %d vezes"):format(id, most, moves))
		t.check(PedClips.Mouth(id, 0) == 0 and PedClips.Mouth(id, 0.9999) == 0, id .. ": o laço da boca dá um pulo")
	end
	t.eq(PedClips.Mouth("Surfista", 0.5), 0, "quem não fala sozinho")
	-- quem dá tchau com a mão ocupada não vira o que está nela: o copo do Norberto, o regador do Seu Chico e a colher de pau da Vó (para onde fica o "em pé" de
	-- cada um, no quadro da mão)
	for id, row in { Executivo = { "Right", { 0, 0, -1 } }, Jardineiro = { "Right", { 0, 1, 0 } }, Vo = { "Left", { 0, 0, -1 } } } :: { [string]: { any } } do
		local side, up = row[1], row[2]
		local wave = BodyClips.Clips[PedClips.Name(id, "Wave")]
		for _, kind in { "Walk", "Idle" } do
			local under = BodyClips.Clips[PedClips.Name(id, kind)]
			for i = 0, 24 do
				local pose = BodyClips.Sample(under, under.Length * i / 25, {})
				for joint, v in BodyClips.Sample(wave, wave.Length * i / 25, {}) do
					pose[joint] = v
				end
				local p = up
				for _, name in { side .. "Wrist", side .. "Elbow", side .. "Shoulder", "Waist", "Root" } do
					local v = pose[name] or { 0, 0, 0 }
					p = rotate(turn(v[1], v[2], v[3]), p)
				end
				t.check(p[2] > 0.88, ("%s: o que leva fica torto no tchau (%.2f)"):format(id, p[2]))
			end
		end
	end
	-- e a outra mão, a que leva a cesta, o fone, a guitarra e o mapa, continua no que estava fazendo
	for id, side in { Vo = "Right", Estudante = "Left", Roqueiro = "Left", Turista = "Left" } do
		for joint in BodyClips.Sample(BodyClips.Clips[PedClips.Name(id, "Wave")], 0.7, {}) do
			t.check(string.sub(joint, 1, #side) ~= side, ("%s: o tchau larga o que está na outra mão (%s)"):format(id, joint))
		end
	end
	-- nenhuma junta dá a volta ao contrário entre dois quadros (acontece quando o giro de uma mão passa de 180 graus: o mapa do turista vira de cabeça para baixo)
	for _, person in LOOK.People do
		for _, kind in { "Walk", "Idle", "Scare", "Flee", "Wave" } do
			local name = PedClips.Name(person.Id, kind)
			local clip = BodyClips.Clips[name]
			local steps = math.ceil(clip.Length * 120)
			local last: { [string]: { number } } = {}
			for i = 0, steps do
				for joint, v in BodyClips.Sample(clip, math.min(clip.Length * i / steps, clip.Length - 1e-6), {}) do
					local now, was = turn(v[1], v[2], v[3]), last[joint]
					if was then
						local same = 0
						for k = 1, 9 do
							same += now[k] * was[k]
						end
						local speed = math.deg(math.acos(math.clamp((same - 1) / 2, -1, 1))) / (clip.Length / steps)
						t.check(speed < 1800, ("%s em %.2f s: %s gira a %.0f graus por segundo"):format(name, clip.Length * i / steps, joint, speed))
					end
					last[joint] = now
				end
			end
		end
	end
	-- quem manda em quem: a mania embaixo, o tchau por cima dela, a fuga e o susto por cima de tudo, e tudo abaixo do nocaute
	local clips = BodyClips.Clips
	t.check(clips.PedVoAnda.Priority < clips.PedAcenoR.Priority and clips.PedAcenoR.Priority < clips.PedVoFuga.Priority and clips.PedVoFuga.Priority < clips.PedVoSusto.Priority, "a ordem dos clipes")
	t.check(clips.PedVoSusto.Length >= LOOK.Scare.Time and clips.PedVoSusto.Length < LOOK.Scare.Time + 0.2, "o pulo não dura o susto")

	---------------------------------------------------------------- a bola do craque
	local balls = 0
	for _, person in LOOK.People do
		balls += if person.Ball then 1 else 0
	end
	t.eq(balls, 1, "uma bola só")
	for _, kind in { "Walk", "Idle" } do
		local x0, y0, z0 = PedClips.Ball(kind, 0)
		local x1, y1, z1 = PedClips.Ball(kind, 1)
		t.check(math.abs(x0 - x1) + math.abs(y0 - y1) + math.abs(z0 - z1) < 1e-6, "a bola pula no fim do " .. kind)
	end
	-- onde um ponto do boneco em pé vai parar na pose, passando pelas juntas dele, da ponta para o meio
	local function follow(pose: any, chain: { string }, p: { number }): { number }
		for _, name in chain do
			local at, v = byName[name].at, pose[name] or { 0, 0, 0 }
			local r = rotate(turn(v[1], v[2], v[3]), { p[1] - at[1], p[2] - at[2], p[3] - at[3] })
			p = { r[1] + at[1] + (v[4] or 0), r[2] + at[2] + (v[5] or 0), r[3] + at[3] + (v[6] or 0) }
		end
		return p
	end
	local function far(p: { number }, q: { number }): number
		return math.sqrt((p[1] - q[1]) ^ 2 + (p[2] - q[2]) ^ 2 + (p[3] - q[3]) ^ 2)
	end
	-- o Jeferson dá tchau com o pastel do cliente escondido atrás, embaixo da caixa: quem está na frente só vê a mão que acena
	local cover = BodyClips.Clips[PedClips.Name("Entregador", "Wave")]
	for i = 3, 11 do -- a mão já chegou lá
		local at = follow(BodyClips.Sample(cover, cover.Length * i / 14, {}), { "RightWrist", "RightElbow", "RightShoulder" }, { 0.99, 1.7, 0 })
		t.check(at[3] > 0.45 and at[1] < 0.8 and at[2] > 1.4 and at[2] < 2.6, ("o pastel do Jeferson à vista no tchau (%.2f, %.2f, %.2f)"):format(at[1], at[2], at[3]))
	end
	local R, NECK, LEG = 0.42, { "Neck", "Waist", "Root" }, { "Ankle", "Knee", "Hip" }
	-- em cada clipe ela não entra no chão, na cabeça nem na barriga; na embaixadinha sobe até a cabeça, e quem toca nela encosta de verdade
	local touch: { [string]: number } = {}
	for _, kind in KINDS do
		local clip = BodyClips.Clips[PedClips.Name("Craque", kind)]
		local last: { number }? = nil
		for i = 0, 200 do
			local u = i / 200
			local pose = BodyClips.Sample(clip, math.min(clip.Length * u, clip.Length - 1e-6), {})
			local x, y, z = PedClips.Ball(kind, math.min(u, 1 - 1e-6))
			local ball = { x, y, z }
			t.check(y >= R - 1e-6, kind .. ": a bola entra no chão")
			t.check(far(ball, follow(pose, NECK, { 0, 4.2, 0 })) > 0.8 + R, ("%s em %.2f: a bola passa por dentro da cabeça"):format(kind, u))
			for _, h in { 2.3, 2.75, 3.2 } do -- o meio do tronco, que tem 0,46 de fundo; no susto e na fuga ela vai do lado, onde ele tem 0,72
				local gap = far(ball, follow(pose, { "Waist", "Root" }, { 0, h, 0 }))
				t.check(gap > (if kind == "Walk" or kind == "Idle" then 0.46 else 0.72) + R - 0.1, ("%s em %.2f: a bola passa por dentro do corpo (%.2f)"):format(kind, u, gap))
				t.check(kind == "Walk" or kind == "Idle" or gap < 1.6, kind .. ": a bola larga o braço")
			end
			t.check(last == nil or far(ball, last) < 0.25, kind .. ": a bola dá um salto")
			last = ball
			if kind == "Idle" then
				for _, side in { "Right", "Left" } do
					local k, chain = if side == "Right" then 1 else -1, { "Root" }
					for j = #LEG, 1, -1 do
						table.insert(chain, 1, side .. LEG[j])
					end
					touch[side] = math.min(touch[side] or 9, far(ball, follow(pose, chain, { 0.39 * k, 0.42, -0.33 })))
				end
				touch.Knee = math.min(touch.Knee or 9, far(ball, follow(pose, { "RightHip", "Root" }, { 0.38, 1.15, -0.27 })))
				touch.Head = math.min(touch.Head or 9, far(ball, follow(pose, NECK, { 0, 5.05, -0.7 })))
			end
		end
	end
	for who, gap in touch do
		t.check(gap > R - 0.14 and gap < R + 0.1, ("embaixadinha: a bola não encosta em %s (%.2f)"):format(who, gap))
	end
end
