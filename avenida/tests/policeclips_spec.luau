--[[
	Os cinco policiais (Config.PoliceLook, Shared/PoliceClips): a ficha, todo jeito existe para os cinco, só a raiz sai do lugar (é o que o BodyAnim sabe fazer), o
	laço emenda, ninguém patina nem afunda no chão, a arma chega na frente em até 0,1 s, o bote emenda do aviso até levantar e um não se mexe como o outro.
	Os modelos do Blender são conferidos no test_policia_3d.py, que mede também cada ponto deles nas poses daqui.
]]

-- tipo = { duração mínima, máxima, repete?, mexe nas pernas? }
local KINDS = {
	Idle = { 4, 6, true, true }, Walk = { 1, 4, true, true }, Run = { 1, 4, true, true }, Alert = { 0.55, 0.55, false, true }, SwingA = { 0.5, 0.5, false, false },
	SwingB = { 0.5, 0.5, false, false }, Ready = { 0.45, 0.45, false, false }, Fly = { 0.6, 0.6, false, true }, Down = { 1.6, 1.6, false, true }, Brace = { 0.7, 0.7, true, true },
	Hit = { 0.35, 0.35, false, true }, Fall = { 1.5, 3, false, true }, Up = { 0.9, 0.9, false, true }, Tired = { 0.9, 1.4, true, true }, Pant = { 0.9, 0.9, true, true },
	Gloat = { 1.6, 1.6, false, true },
}
-- os que fazem o mesmo papel de um clipe de hoje: o servidor conta com o tempo dele
local TODAY = { Ready = "DiveReady", Fly = "Dive", Down = "DiveDown", Brace = "Brace", Pant = "Pant" }
local SPEEDS = { Walk = { 5, 8, 12, 17, 22 }, Run = { 12, 21, 30, 38, 46 } } -- studs/s: o passeio, e da Praia ao Centro Financeiro (com folga)
local LENGTH = { Novato = 2, Magrela = 1.6, Bigode = 1.5, Coxinha = 0.95, Lurdinha = 1.5 } -- da mão até a ponta da arma (studs, já no tamanho dele)
local SWINGS = { "SwingA", "SwingB" }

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
	local PoliceClips = t.require("ReplicatedStorage/Shared/PoliceClips")
	local LOOK = Config.PoliceLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 5, "são cinco policiais")
	for i, id in { "Novato", "Magrela", "Bigode", "Coxinha", "Lurdinha" } do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem dos cinco é contrato")
		t.eq(person.Kind, id, id .. ": o tipo que o servidor manda para a tela")
		t.eq(person.Model, "Pol" .. id, "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Scale[1] >= 0.8 and person.Scale[1] <= 1.22 and person.Scale[2] >= 0.8 and person.Scale[2] <= 1.3, id .. ": tamanho fora do combinado")
		t.check(person.Extras == nil, id .. ": a reserva é o uniforme de hoje, não peças soltas")
		t.check(person.Eyes == true and #person.Wink == 2 and type(person.Scream) == "string" and #person.Calm > 0 and #person.Angry > 0, id .. ": falta uma cara")
		t.check(#person.Hat >= 2 and #person.Hat <= 8, id .. ": o chapéu que voa")
		for _, list in { person.Wink, person.Calm, person.Angry, person.Hat, { person.Scream } } do
			for _, label in list do
				t.check(PedRig.Limb(label) == "Head", id .. ": " .. label .. " não é da cabeça")
			end
		end
		t.check(#person.Tool.At == 3 and #person.Tool.Turn == 3 and person.Swing.Volume > 0 and person.Swing.Volume <= 1, id .. ": a arma")
		local limbs = 0
		for _, piece in PedRig.Pieces(LOOK, person) do
			if piece.main then
				t.check(piece.color ~= nil, id .. ": " .. piece.limb .. " sem cor")
				limbs += 1
			end
		end
		t.eq(limbs, 15, id .. ": as 15 peças do corpo")
	end

	---------------------------------------------------------------- as contas do corpo
	PoliceClips.Register(BodyClips.Clips, LOOK)
	for _, person in LOOK.People do
		for kind in PoliceClips.Kinds do -- são muitos: cada um só faz as contas na primeira vez em que toca
			local clip = BodyClips.Clips[PoliceClips.Name(person.Id, kind)]
			t.check(clip.Make ~= nil or kind == "Pant" or kind == "Tired", person.Id .. kind .. ": faz as contas logo na entrada do jogo")
			ClipRig.Warm(clip)
		end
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
	local function clipOf(person: any, kind: string): any
		return BodyClips.Clips[PoliceClips.Name(person.Id, kind)]
	end
	local function sample(clip: any, seconds: number): any
		return BodyClips.Sample(clip, math.min(seconds, clip.Length - 1e-5), {})
	end
	local function at(person: any, kind: string, seconds: number): { [string]: CF }
		return solve(person, sample(clipOf(person, kind), seconds))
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
	-- o meio da mão no boneco em pé: onde ela segura a arma; e a ponta da arma, que sai dali para a frente
	local function palm(person: any, side: string): V
		local grip = person.Tool.At
		return { (if side == "Right" then 1 else -1) * grip[1] * person.Scale[2], grip[2] * person.Scale[1], grip[3] * person.Scale[2] }
	end
	local function tip(person: any, body: { [string]: CF }): V
		local p = palm(person, "Right")
		return point(body.RightHand, { p[1], p[2], p[3] - LENGTH[person.Id] })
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

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind in PoliceClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	local LEGS = { "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle" }
	for _, person in LOOK.People do
		for kind, rule in KINDS do
			local name = PoliceClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.eq(name, "Pol" .. person.Id .. kind, "o nome do clipe")
			t.check(PoliceClips.Kinds[kind] and clip ~= nil, "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			local lowest, hips, palms = math.huge, math.huge, math.huge
			for i = 0, 80 do
				local pose = sample(clip, clip.Length * i / 80)
				for joint, v in pose do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for k, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
						t.check(k < 4 or joint == "Root" or math.abs(n) < 1e-6, ("%s: %s sai do lugar, e no jogo só a raiz anda"):format(name, joint))
					end
				end
				if not rule[4] then
					for _, joint in LEGS do
						t.check(pose[joint] == nil, name .. " mexe nas pernas: elas são da corrida, que está por baixo")
					end
				end
				local body = solve(person, pose)
				for _, side in { "Right", "Left" } do
					lowest = math.min(lowest, (sole(person, body, side)))
					palms = math.min(palms, point(body[side .. "Hand"], palm(person, side))[2])
				end
				hips = math.min(hips, point(body.LowerTorso, { 0, 1.62 * person.Scale[1], 0.2 * person.Scale[2] })[2])
			end
			if rule[4] then
				t.check(lowest > -0.07, ("%s: a sola entra %.2f no chão"):format(name, -lowest))
				t.check(kind == "Fly" or lowest < 0.12, ("%s: nunca encosta no chão (%.2f)"):format(name, lowest))
			end
			t.check(hips > 0, ("%s: o traseiro entra no chão (%.2f)"):format(name, hips))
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
		t.eq(clipOf(person, "Pant"), clipOf(person, "Tired"), person.Id .. ": cansado é um clipe só, com os dois nomes")
		-- os que fazem o papel de um clipe de hoje duram o mesmo e esperam no mesmo pedaço
		for kind, old in TODAY do
			local clip, was = clipOf(person, kind), BodyClips.Get(old)
			t.check(math.abs(clip.Length - was.Length) < 1e-6 and clip.Looped == (was.Looped or false), ("%s%s: o de hoje dura %.2f s"):format(person.Id, kind, was.Length))
			t.eq(clip.HoldFrom, was.HoldFrom, person.Id .. kind .. ": onde começa a espera")
			t.eq(clip.HoldAt, was.HoldAt, person.Id .. kind .. ": onde acaba a espera")
		end
	end

	---------------------------------------------------------------- o pé não patina, no passeio e na corrida
	for _, person in LOOK.People do
		for kind, speeds in SPEEDS do
			local clip = clipOf(person, kind)
			local steady = PoliceClips.Rate(person, kind, 20) / 20
			for _, speed in speeds do
				local rate = PoliceClips.Rate(person, kind, speed)
				t.check(math.abs(rate / speed - steady) < 1e-6, ("%s%s: a %d studs/s o passo não acompanha"):format(person.Id, kind, speed))
				t.check(rate > 0.5 and rate < 9, ("%s%s: %.1f passadas por segundo a %d studs/s"):format(person.Id, kind, rate, speed))
			end
			-- quanto a sola escorrega: enquanto está no chão, a ponta do pé anda para trás na velocidade em que o corpo vai para a frente
			local rate, speed, duty = PoliceClips.Rate(person, kind, 20), 20, PoliceClips.Styles[person.Id][kind].Duty
			for _, side in { "Right", "Left" } do
				local worst, high, lift = 0, 0, 0
				for step = 0, clip.Length - 1 do
					local start = step + (if side == "Right" then 0 else 0.5)
					local from = 0
					for i = 0, 24 do
						local low, z = sole(person, at(person, kind, (start + duty * i / 24) % clip.Length), side)
						from = if i == 0 then z else from
						worst = math.max(worst, math.abs(z - from - speed * duty * i / 24 / rate))
						high = math.max(high, low)
					end
					for i = 1, 11 do -- o ponto mais alto do pé no ar
						lift = math.max(lift, (sole(person, at(person, kind, (start + duty + (1 - duty) * i / 12) % clip.Length), side)))
					end
				end
				t.check(worst < 0.12, ("%s%s: o pé %s escorrega %.2f studs"):format(person.Id, kind, side, worst))
				t.check(high < 0.12, ("%s%s: o pé %s sai %.2f do chão na hora de pisar"):format(person.Id, kind, side, high))
				t.check(lift > (if kind == "Run" then 0.15 else 0.08) * person.Scale[1], ("%s%s: o pé %s arrasta (%.2f)"):format(person.Id, kind, side, lift))
			end
		end
		t.eq(PoliceClips.Rate(person, "SwingA", 30), 1, "o que não anda tem o tempo dele")
	end
	t.eq(PoliceClips.Rate({ Id = "Ninguem", Scale = { 1, 1 } }, "Run", 30), 1, "quem não existe não tem passo")

	---------------------------------------------------------------- o golpe: o servidor avisa quando já acertou, então a arma está na pessoa em até 0,1 s, e depois segue
	for _, person in LOOK.People do
		local up = person.Scale[1]
		for _, kind in SWINGS do
			local name = person.Id .. kind
			local best, when = math.huge, 0
			for i = 0, 20 do
				local s = 0.1 * i / 20
				local p = tip(person, at(person, kind, s))
				-- longe à frente, no meio dele e na altura de quem apanha
				if p[3] < best and math.abs(p[1]) < 1 and p[2] > 0.8 and p[2] < 4.6 then
					best, when = p[3], s
				end
			end
			t.check(best < -(1 * up + LENGTH[person.Id] * 0.8), ("%s: em 0,1 s a ponta da arma só chega a %.2f à frente"):format(name, -best))
			t.check(when > 0.03, name .. ": já começa no fim do golpe")
			local clip = clipOf(person, kind)
			local a, b = tip(person, at(person, kind, 0)), tip(person, at(person, kind, 0.08))
			t.check(math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2) > 1.6 * up, name .. ": a arma mal sai do lugar")
			local more = 0
			for i = 1, 8 do
				more = math.max(more, (gap(sample(clip, 0.08), sample(clip, 0.08 + 0.03 * i))))
			end
			t.check(more > 30, ("%s: depois de acertar, para no lugar (%.0f graus)"):format(name, more))
		end
		local most = 0
		for i = 0, 5 do
			most = math.max(most, (gap(sample(clipOf(person, "SwingA"), 0.02 * i), sample(clipOf(person, "SwingB"), 0.02 * i))))
		end
		t.check(most > 45, ("%s: os dois golpes são quase o mesmo (%.0f graus)"):format(person.Id, most))
	end

	---------------------------------------------------------------- o bote: o aviso se lê de longe, e uma pose emenda na outra até ele estar em pé de novo
	local UPPER = { Root = true, Waist = true, Neck = true, RightShoulder = true, RightElbow = true, LeftShoulder = true, LeftElbow = true }
	for _, person in LOOK.People do
		local id, up, side = person.Id, person.Scale[1], person.Scale[2]
		local ready, flight, down = clipOf(person, "Ready"), clipOf(person, "Fly"), clipOf(person, "Down")
		local crown = { 0, 4.2 * up, 0 }
		local high, wide = -math.huge, 0
		for i = 0, 30 do
			local body = at(person, "Ready", 0.45 * i / 30)
			high = math.max(high, point(body.Head, crown)[2])
			wide = math.max(wide, point(body.RightHand, palm(person, "Right"))[1] - point(body.LeftHand, palm(person, "Left"))[1])
		end
		local crouch = at(person, "Ready", 0.4)
		t.check(high - point(crouch.Head, crown)[2] > 0.3 * up, ("%s: no aviso do bote a cabeça só desce %.2f"):format(id, high - point(crouch.Head, crown)[2]))
		t.check(wide > 2 * 0.8 * side + 1.1 * up, ("%s: no aviso do bote os braços só abrem %.2f"):format(id, wide))
		local far, joint = gap(sample(ready, ready.Length), sample(flight, 0), UPPER)
		t.check(far < 60, ("%s: do aviso para o voo, %s pula %.0f graus"):format(id, joint, far))
		far, joint = gap(sample(flight, flight.Length), sample(down, 0))
		t.check(far < 6, ("%s: do voo para o chão, %s pula %.0f graus"):format(id, joint, far))
		t.check(math.abs(sample(flight, flight.Length).Root[5] - sample(down, 0).Root[5]) < 0.05, id .. ": do voo para o chão a altura pula")
		-- deitado de verdade na espera (que vai e volta entre os dois quadros), e em pé no fim
		local waits = 0
		for i = 0, 8 do
			local pose = sample(down, down.HoldFrom + (down.HoldAt - down.HoldFrom) * i / 8)
			t.check(math.deg(pose.Root[1]) < -70, ("%s: no chão a %.0f graus"):format(id, math.deg(pose.Root[1])))
			waits = math.max(waits, (gap(sample(down, down.HoldFrom), pose)))
		end
		t.check(waits > 8, ("%s: espera no chão feito estátua (%.0f graus)"):format(id, waits))
		local stood = at(person, "Down", down.Length)
		t.check(point(stood.LowerTorso, { 0, 1.9 * up, 0 })[2] > 1.75 * up and (gap(sample(down, down.Length), {}, { Root = true })) < 5, id .. ": não acaba em pé")
		-- fechando a rua: de braços abertos o tempo todo
		for i = 0, 10 do
			local body = at(person, "Brace", 0.07 * i)
			local open = point(body.RightHand, palm(person, "Right"))[1] - point(body.LeftHand, palm(person, "Left"))[1]
			t.check(open > 2 * 0.8 * side + 1.5 * up, ("%s: fechando a rua com os braços a %.2f"):format(id, open))
		end
	end

	---------------------------------------------------------------- a queda: senta, fica tonto e o levantar emenda
	for _, person in LOOK.People do
		local id, up = person.Id, person.Scale[1]
		local fall, rise = clipOf(person, "Fall"), clipOf(person, "Up")
		t.check(fall.HoldFrom > PoliceClips.FallTime and fall.HoldAt > fall.HoldFrom and fall.HoldAt <= fall.Length + 1e-6, id .. ": o Fall espera no tonto")
		t.check(math.abs(PoliceClips.FallTime - ClipRig.FallTime) < 1e-6, "o tombo dura o mesmo dos ladrões")
		local far, joint = gap(sample(fall, fall.Length), sample(rise, 0))
		t.check(far < 40, ("%s: do tonto para o levantar, %s pula %.0f graus"):format(id, joint, far))
		t.check((gap(sample(fall, fall.HoldFrom), sample(fall, (fall.HoldFrom + fall.HoldAt) / 2))) > 8, id .. ": tonto parado")
		local low, stood = at(person, "Fall", fall.HoldFrom + 0.3).LowerTorso, at(person, "Up", rise.Length).LowerTorso
		t.check(point(low, { 0, 1.9 * up, 0 })[2] < 0.75 * up, id .. ": tonto em pé")
		t.check(point(stood, { 0, 1.9 * up, 0 })[2] > 1.75 * up, id .. ": o Up não levanta")
		-- quem manda em quem: o golpe por cima da corrida, e a pancada por cima do golpe
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Walk") and p("Walk") == p("Run") and p("Run") < p("SwingA") and p("Run") < p("Ready") and p("SwingA") < p("Hit") and p("SwingB") < p("Fall"), id .. ": a ordem dos clipes")
	end

	---------------------------------------------------------------- de plantão: o peso muda de perna, a cabeça olha em volta e as mãos fazem a mania
	for _, person in LOOK.People do
		local clip = clipOf(person, "Idle")
		local left, right, looks, busy = 0, 0, 0, 0
		local first = sample(clip, 0)
		for i = 0, 60 do
			local pose = sample(clip, clip.Length * i / 60)
			left, right = math.min(left, pose.Root[4]), math.max(right, pose.Root[4])
			looks = math.max(looks, (gap(first, pose, { Neck = true })))
			busy = math.max(busy, (gap(first, pose, { RightShoulder = true, LeftShoulder = true, RightElbow = true, LeftElbow = true })))
		end
		t.check(left < -0.04 and right > 0.04, person.Id .. ": o peso não muda de perna")
		t.check(looks > 14, ("%s: a cabeça só mexe %.0f graus"):format(person.Id, looks))
		t.check(busy > 40, ("%s: cadê a mania? (%.0f graus)"):format(person.Id, busy))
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
	for kind in KINDS do
		for i = 1, #LOOK.People do
			for k = i + 1, #LOOK.People do
				local one, two = LOOK.People[i], LOOK.People[k]
				local a, b = clipOf(one, kind), clipOf(two, kind)
				local sum = 0
				for step = 0, 15 do
					sum += (gap(sample(a, a.Length * step / 16), sample(b, b.Length * step / 16)))
				end
				t.check(sum / 16 > 35, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, sum / 16))
			end
		end
	end
end
