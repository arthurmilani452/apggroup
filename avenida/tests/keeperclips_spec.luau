--[[
	Os seguranças da casa (Config.KeeperLook, Shared/KeeperClips): todo jeito existe para todos, o laço emenda, ninguém patina nem afunda, a mania tem a volta e os
	instantes do KeeperActs (é por eles que o HomeKeeper solta o Z do sono, o tapa do chinelo e o rangido), o golpe chega na pessoa em até 0,1 s, a arma não entra no
	chão nem na própria cabeça, quem derrubou alguém olha para o chão, e um não se mexe como o outro.
	Os modelos do Blender são conferidos no test_segurancas_casa.py.
]]

local IDS = { "Ze", "Neide", "Tonhao", "Trovao", "Cavaleiro" } -- a ordem dos níveis da casa
-- tipo = { duração mínima, máxima, repete? }
local KINDS = {
	Idle = { 1.5, 7.5, true }, Walk = { 1, 4, true }, Run = { 1, 4, true }, Alert = { 0.55, 0.65, false }, SwingA = { 0.45, 0.55, false }, SwingB = { 0.45, 0.55, false },
	Hit = { 0.3, 0.4, false }, Fall = { 1.5, 3, false }, Up = { 0.85, 0.95, false }, Tired = { 0.9, 1.4, true }, Gloat = { 1.4, 1.7, false },
	Arrive = { 0.9, 0.9, false }, Dust = { 1.7, 1.7, false },
}
local STEPS = { Walk = { 5, 6, 8, 12 }, Run = { 12, 20, 31.5, 34.5, 46 } } -- a que velocidades cada andar toca (studs/s)
local OWN = { "Idle", "Walk", "Run", "Alert", "SwingA", "SwingB", "Gloat", "Dust", "Tired" } -- o que tem de ser diferente entre eles
local FRAMES = { Idle = 91, Walk = 70, Run = 70 } -- quantos quadros cada um pode ter (as contas pesam na primeira vez em que toca); os outros, 34
local DEEP, INSIDE = 3.7, 0.42 -- a entrada: a tela leva o corpo tantos studs para dentro, neste tempo, freando

type V = { number }
type CF = { r: V, o: V }

-- os pontos de cada arma, a partir do cabo e com a ponta para +y (como ela é desenhada no SegurancasCasa.py)
local WEAPONS: { [string]: { V } } = {
	Ze = { { 0, 0.5, 0 }, { 0.3, 0.75, 0 }, { -0.3, 0.75, 0 }, { 0.46, 0.9, 0 }, { -0.46, 0.9, 0 }, { 0, 1.05, 0 }, { 0, -0.62, 0 } }, -- a lanternona
	Neide = { { 0, 0.6, 0 }, { 0, 1.1, 0 }, { 0, 1.6, 0 }, { 0.36, 0.56, 0 }, { -0.34, 0.56, 0 }, { 0.3, 1.36, 0 }, { -0.29, 1.36, 0 }, { 0.18, 0.52, 0.28 }, { -0.18, 0.52, 0.28 }, { 0, -0.42, 0 } }, -- o chinelo
	Cavaleiro = { { 0, 1.5, -0.785 }, { 0, 1.5, 0.68 }, { 0, 2, -0.3 }, { 0, 2, 0.3 }, { 0.5, 1.5, -0.3 }, { -0.5, 1.5, -0.3 }, { 0.5, 1.5, 0.3 }, { -0.5, 1.5, 0.3 }, { 0, 0.9, 0 }, { 0, -0.78, 0 } }, -- o martelão: as duas caras, em volta, o cabo e a bolota
}
-- quem bate com o corpo: { membro, ponto no boneco padrão em pé } do que chega na pessoa em cada golpe
local BLOWS: { [string]: { [string]: { { any } } } } = {
	Tonhao = { -- o tapa (o meio da mão e a ponta dos dedos) e a barriga
		SwingA = { { "RightHand", { 1, 1.65, 0 } }, { "RightHand", { 1, 1.25, 0 } } }, SwingB = { { "UpperTorso", { 0, 2.4, -0.62 } }, { "UpperTorso", { 0, 2.8, -0.82 } } },
	},
	Trovao = { -- o cotovelo e as pontas das duas botas
		SwingA = { { "RightUpperArm", { 0.93, 2.52, 0 } }, { "RightLowerArm", { 0.93, 2.52, 0 } } }, SwingB = { { "RightFoot", { 0.39, 0, -0.66 } }, { "LeftFoot", { -0.39, 0, -0.66 } } },
	},
}
-- a saia da Dona Neide (HipSaia no SegurancasCasa.py), no tamanho dela e já sem a prega: { altura, meia largura, fundura, o meio em z }; e a frente da perna, no
-- boneco padrão: a canela e a coxa
local SKIRT = { { 0.88, 1.12, 1.02, 0 }, { 0.98, 1.08, 0.98, 0 }, { 1.08, 1.06, 0.96, 0 }, { 1.4, 0.92, 0.82, -0.03 }, { 1.74, 0.75, 0.65, -0.06 } }
local LEG = { LowerLeg = { { 0.39, 0.5, -0.18 }, { 0.38, 0.86, -0.23 }, { 0.38, 1.08, -0.23 }, { 0.56, 0.86, -0.15 } }, UpperLeg = { { 0.38, 1.12, -0.24 }, { 0.37, 1.5, -0.31 }, { 0.57, 1.12, -0.15 } } }

-- a beirada do escudo do Cavaleiro (ForeLBeira), no boneco padrão
local SHIELD = { { -1.52, 2.72, -0.65 }, { -1.51, 2.15, -0.78 }, { -1.4, 1.89, -0.73 }, { -1.23, 1.65, -0.65 }, { -1.38, 2.83, -0.21 }, { -1.23, 2.71, 0.29 }, { -1.04, 1.62, -0.21 } }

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

local function far(a: V, b: V): number
	return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local BodyClips = t.require("ReplicatedStorage/Shared/BodyClips")
	local ModelNames = t.require("ReplicatedStorage/Shared/ModelNames")
	local PedRig = t.require("ReplicatedStorage/Shared/PedRig")
	local KeeperActs = t.require("ReplicatedStorage/Shared/KeeperActs")
	local KeeperClips = t.require("ReplicatedStorage/Shared/KeeperClips")
	local LOOK = Config.KeeperLook
	local joints = PedRig.Joints(LOOK.Rig)
	local byName = {}
	for _, j in joints do
		byName[j.name] = j
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, #IDS, "um por nível da casa")
	for i, id in IDS do
		local person = LOOK.People[i]
		t.eq(person.Id, id, "a ordem deles é a dos níveis")
		t.eq(person.Kind, Config.HomeGuards.Guard.Levels[i].Kind, id .. ": o tipo dele é o do nível")
		t.check(Config.Guards[person.Kind] ~= nil and KeeperActs.Loop[person.Kind] ~= nil, id .. ": tipo que não existe")
		t.eq(person.Model, "Cas" .. id, "o modelo de " .. id)
		t.check(Config.Models[person.Model] ~= nil and ModelNames.ServerOnly(person.Model), person.Model .. " fora do Config.Models, ou indo para as telas")
		t.check(person.Scale[1] >= 0.8 and person.Scale[1] <= 1.22 and person.Scale[2] >= 0.8 and person.Scale[2] <= 1.3, id .. ": não passa na porta")
		t.check(#person.Tool.At == 3 and #person.Tool.Turn == 3, id .. ": falta o lugar ou o giro da arma")
		t.check(Config.Sounds[person.Swing.Sound] ~= nil and person.Swing.Volume > 0 and person.Swing.Volume <= 1 and person.Swing.Speed > 0.5, id .. ": o som do golpe")
		t.eq(person.Swing.Sound, "Hit_" .. Config.HomeGuards.Guard.Levels[i].Swing, id .. ": o som de sempre")
		t.check(#person.Hat <= 8, id .. ": o que voa quando ele cai")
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
		t.check(KeeperClips.Styles[id] ~= nil, id .. ": sem jeito de se mexer")
		t.check(WEAPONS[id] ~= nil or BLOWS[id] ~= nil, id .. ": sem golpe no teste")
	end

	---------------------------------------------------------------- as contas do corpo
	KeeperClips.Register(BodyClips.Clips, LOOK)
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
		return BodyClips.Clips[KeeperClips.Name(person.Id, kind)]
	end
	local function at(person: any, kind: string, seconds: number): { [string]: CF }
		return solve(person, BodyClips.Sample(clipOf(person, kind), seconds, {}))
	end
	-- um ponto do boneco padrão em pé, no membro dele e no tamanho da pessoa
	local function spot(person: any, body: { [string]: CF }, limb: string, p: V): V
		return point(body[limb], { p[1] * person.Scale[2], p[2] * person.Scale[1], p[3] * person.Scale[2] })
	end
	-- a sola de um pé: a altura do ponto mais baixo dela, e onde está a ponta do pé ao longo do caminho (z)
	local function sole(person: any, body: { [string]: CF }, side: string): (number, number)
		local k = if side == "Right" then 1 else -1
		local low = math.huge
		for _, x in { 0.2, 0.39, 0.58 } do
			for _, d in { -0.66, -0.4, 0, 0.36 } do
				low = math.min(low, spot(person, body, side .. "Foot", { x * k, 0, d })[2])
			end
		end
		return low, spot(person, body, side .. "Foot", { 0.39 * k, 0, -0.66 })[3]
	end
	-- o meio da mão (o cabo da arma, e o mesmo lugar do outro lado)
	local function palm(person: any, body: { [string]: CF }, side: string): V
		return spot(person, body, side .. "Hand", { if side == "Right" then person.Tool.At[1] else -1, 1.65, 0 })
	end
	-- os pontos da arma no mundo
	local function weapon(person: any, body: { [string]: CF }): { V }
		local tool = person.Tool
		local grip = spot(person, body, "RightHand", tool.At)
		local r = mul(body.RightHand.r, turn(math.rad(tool.Turn[1]), math.rad(tool.Turn[2]), math.rad(tool.Turn[3])))
		local list = {}
		for i, p in WEAPONS[person.Id] or {} do
			local q = rotate(r, p)
			list[i] = { grip[1] + q[1], grip[2] + q[2], grip[3] + q[3] }
		end
		return list
	end
	local function each(person: any, kind: string, n: number, fn: (body: { [string]: CF }, when: number) -> ())
		local clip = clipOf(person, kind)
		for i = 0, n do
			local when = math.min(clip.Length * i / n, clip.Length - 1e-5)
			fn(at(person, kind, when), when)
		end
	end

	---------------------------------------------------------------- todo jeito existe, tem juntas de verdade, emenda e não afunda
	for kind in KeeperClips.Kinds do
		t.check(KINDS[kind] ~= nil, "tipo novo sem teste: " .. kind)
	end
	for _, person in LOOK.People do
		for kind, rule in KINDS do
			local name = KeeperClips.Name(person.Id, kind)
			local clip = clipOf(person, kind)
			t.check(KeeperClips.Kinds[kind] and clip ~= nil and name:sub(1, 3) == "Cas", "falta o clipe " .. name)
			t.check(clip.Length >= rule[1] - 1e-6 and clip.Length <= rule[2] + 1e-6, ("%s dura %.2f s"):format(name, clip.Length))
			t.eq(clip.Looped, rule[3], name .. ": repete?")
			local count = #(if clip.Make then clip.Make() else clip.Keys)
			t.check(count <= (FRAMES[kind] or 34), ("%s: %d quadros"):format(name, count))
			local lowest, hips, palms, tip, tipAt, covered = math.huge, math.huge, math.huge, math.huge, 0, 0
			each(person, kind, 80, function(body, when)
				for joint, v in BodyClips.Sample(clip, when, {}) do
					t.check(byName[joint] ~= nil, name .. ": junta " .. joint)
					for _, n in v do
						t.check(n == n and math.abs(n) < 40, name .. ": número estranho em " .. joint)
					end
				end
				for _, side in { "Right", "Left" } do
					lowest = math.min(lowest, (sole(person, body, side)))
					palms = math.min(palms, palm(person, body, side)[2])
				end
				hips = math.min(hips, spot(person, body, "LowerTorso", { 0, 1.62, 0.2 })[2])
				-- a arma: nunca dentro do chão, e quase nunca entre a cara e quem olha de frente
				local eyes, hides = point(body.Head, { 0, 3.4 * person.Scale[1] + 0.72 * person.Head, -0.6 * person.Head }), false
				for _, p in weapon(person, body) do
					if p[2] < tip then
						tip, tipAt = p[2], when
					end
					hides = hides or (math.abs(p[1] - eyes[1]) < 0.42 * person.Head and math.abs(p[2] - eyes[2]) < 0.3 * person.Head and p[3] < eyes[3])
				end
				covered += if hides then 1 / 81 else 0
			end)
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

	---------------------------------------------------------------- a mania: a volta e os instantes são os do KeeperActs
	local people: { [string]: any } = {}
	for _, person in LOOK.People do
		people[person.Id] = person
		local loop = KeeperActs.Loop[person.Kind]
		t.check(math.abs(clipOf(person, "Idle").Length - loop) < 1e-6, ("%s: a mania dura %.2f s, e a volta do KeeperActs é de %.2f"):format(person.Id, clipOf(person, "Idle").Length, loop))
		t.check(math.abs(clipOf(person, "Dust").Length - KeeperActs.DustTime) < 1e-6 and math.abs(clipOf(person, "Alert").Length - KeeperActs.WakeTime) < 1e-6, person.Id .. ": o susto e a limpeza têm o tempo do KeeperActs")
	end
	-- para onde a cara aponta: { x, y, z }
	local function gaze(body: { [string]: CF }): V
		return rotate(body.Head.r, { 0, 0, -1 })
	end
	local function beats(id: string): { number }
		local list = {}
		for _, row in KeeperActs.Beats["Casa" .. id] do
			table.insert(list, row[1])
		end
		return list
	end
	if people.Ze then -- dorme de queixo no peito em cada Z; no tranco a cabeça levanta, e depois cai de novo
		for _, when in beats("Ze") do
			local now, before = gaze(at(people.Ze, "Idle", when))[2], gaze(at(people.Ze, "Idle", when - 0.35))[2]
			t.check(now < -0.35, ("o Zé não está dormindo no Z de %.1f s"):format(when))
			t.check(now > before + 0.02, ("o peito do Zé não enche no Z de %.1f s"):format(when))
		end
		t.check(gaze(at(people.Ze, "Idle", 3.7))[2] > -0.15, "o Zé não acorda no tranco")
		t.check(gaze(at(people.Ze, "Idle", 4.7))[2] < -0.35, "o Zé não dorme de novo")
		-- e de olho fechado, que só abre no tranco
		for _, when in beats("Ze") do
			t.check(KeeperClips.Eyes("Ze", "Idle", when / 4.8) < 0.2, ("o Zé dorme de olho aberto no Z de %.1f s"):format(when))
		end
		t.check(KeeperClips.Eyes("Ze", "Idle", 3.8 / 4.8) > 0.95, "o Zé não abre o olho no tranco")
		t.check(math.abs(KeeperClips.Eyes("Ze", "Idle", 0) - KeeperClips.Eyes("Ze", "Idle", 1)) < 0.02, "o olho do Zé dá um pulo na emenda da mania")
	end
	for _, person in LOOK.People do -- acordado, o olho é sempre aberto (quem pisca é a tela)
		for kind in KINDS do
			t.check((person.Id == "Ze" and kind == "Idle") or KeeperClips.Eyes(person.Id, kind, 0.5) == 1, person.Id .. kind .. ": de olho fechado")
		end
	end
	t.eq(KeeperClips.Eyes("Ninguem", "Idle", 0.5), 1, "quem não existe tem o olho aberto")

	if people.Cavaleiro then -- o punho no peito da armadura na hora do rangido, e longe dele antes; e a cabeça abaixa junto
		local person = people.Cavaleiro
		local function chest(when: number): number -- quanto o meio da mão está na frente do brasão do peito
			local body = at(person, "Idle", when)
			return far(palm(person, body, "Right"), spot(person, body, "UpperTorso", { 0.2, 2.78, -1.12 }))
		end
		for _, when in beats("Cavaleiro") do
			t.check(chest(when + 0.02) < 0.5, ("o punho do Cavaleiro não bate no peito no rangido de %.1f s (%.2f)"):format(when, chest(when + 0.02)))
			t.check(chest(when - 0.8) > 0.8, ("o punho do Cavaleiro já está no peito antes do rangido de %.1f s (%.2f)"):format(when, chest(when - 0.8)))
			t.check(chest(when) < chest(when - 0.2) - 0.1, ("o punho do Cavaleiro não vai para o peito no rangido de %.1f s"):format(when))
		end
		-- CLANG: o martelão bate no escudo no susto (0,41 s) e, duas vezes, na porta (0,19 e 0,42 s), e abre bem entre uma pancada e outra
		local function clang(kind: string, when: number): number
			local body, near = at(person, kind, when), 99
			local list = weapon(person, body)
			for _, rim in SHIELD do
				local p = spot(person, body, "LeftLowerArm", rim)
				for k = 1, 9 do -- (as duas caras, em volta e o cabo, sem a bolota)
					near = math.min(near, far(list[k], p))
				end
			end
			return near
		end
		for _, row in { { "Alert", 0.41, 0.2 }, { "Dust", 0.19, 0.3 }, { "Dust", 0.42, 0.3 } } do
			t.check(clang(row[1], row[2]) < 0.45, ("o martelão do Cavaleiro não chega no escudo no %s, em %.2f s (%.2f)"):format(row[1], row[2], clang(row[1], row[2])))
			t.check(clang(row[1], row[3]) > 1.2, ("o martelão do Cavaleiro não abre antes da pancada no escudo, no %s (%.2f)"):format(row[1], clang(row[1], row[3])))
		end
	end

	if people.Neide then -- o chinelo na palma da outra mão em cada tapa, e longe dela antes
		-- do meio da palma até o chinelo: a reta do cabo até a ponta
		local function gapToSlipper(when: number): number
			local body = at(people.Neide, "Idle", when)
			local list, hold, near = weapon(people.Neide, body), palm(people.Neide, body, "Left"), 99
			for k = 0, 20 do
				local a, b = list[#list], list[3]
				near = math.min(near, far(hold, { a[1] + (b[1] - a[1]) * k / 20, a[2] + (b[2] - a[2]) * k / 20, a[3] + (b[3] - a[3]) * k / 20 }))
			end
			return near
		end
		for _, when in beats("Neide") do
			t.check(gapToSlipper(when + 0.02) < 0.4, ("o chinelo da Neide não chega na mão no tapa de %.2f s (%.2f)"):format(when, gapToSlipper(when + 0.02)))
			t.check(gapToSlipper(when - 0.12) > 0.7, ("o chinelo da Neide já está na mão antes do tapa de %.2f s (%.2f)"):format(when, gapToSlipper(when - 0.12)))
		end
		-- a saia é dura (vai no quadril): parada, andando, correndo e bufando, o joelho não pode furar o pano
		local function pokes(body: { [string]: CF }): number
			local person, hip, worst = people.Neide, body.LowerTorso, 0
			for part, points in LEG do
				for _, side in { 1, -1 } do
					for _, v in points do
						local w = spot(person, body, (if side == 1 then "Right" else "Left") .. part, { side * v[1], v[2], v[3] })
						local d, r = { w[1] - hip.o[1], w[2] - hip.o[2], w[3] - hip.o[3] }, hip.r
						local x, y, z = r[1] * d[1] + r[4] * d[2] + r[7] * d[3], r[2] * d[1] + r[5] * d[2] + r[8] * d[3], r[3] * d[1] + r[6] * d[2] + r[9] * d[3]
						for i = 2, #SKIRT do
							local a, b = SKIRT[i - 1], SKIRT[i]
							if y >= a[1] and y <= b[1] then
								local k = (y - a[1]) / (b[1] - a[1])
								local wide, deep, middle = a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k, a[4] + (b[4] - a[4]) * k
								worst = math.max(worst, ((math.abs(x) / wide) ^ 2.2 + (math.abs(z - middle) / deep) ^ 2.2) ^ (1 / 2.2) - 1)
							end
						end
					end
				end
			end
			return worst
		end
		for _, kind in { "Idle", "Walk", "Run", "Tired", "Alert", "Arrive", "Dust", "SwingA", "SwingB" } do
			each(people.Neide, kind, 80, function(body, when)
				local out = pokes(body)
				t.check(out < 0.04, ("Neide%s em %.2f: a perna fura a saia (%.0f%% para fora)"):format(kind, when, 100 * out))
			end)
		end
	end

	---------------------------------------------------------------- o pé não patina, no passeio e na corrida
	for _, person in LOOK.People do
		for kind, speeds in STEPS do
			local clip = clipOf(person, kind)
			local steady = KeeperClips.Rate(person, kind, 20) / 20
			for _, speed in speeds do
				local rate = KeeperClips.Rate(person, kind, speed)
				t.check(math.abs(rate / speed - steady) < 1e-6, ("%s%s: a %.1f studs/s o passo não acompanha"):format(person.Id, kind, speed))
				t.check(rate > 0.5 and rate < 9, ("%s%s: %.1f passadas por segundo"):format(person.Id, kind, rate))
			end
			-- quanto a sola escorrega: enquanto está no chão, a ponta do pé anda para trás na velocidade em que o corpo vai para a frente
			local rate, speed, duty = KeeperClips.Rate(person, kind, 30), 30, KeeperClips.Styles[person.Id][kind].Duty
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
		t.eq(KeeperClips.Rate(person, "Idle", 30), 1, "o que não anda tem o tempo dele")
		t.eq(KeeperClips.Rate({ Id = "Ninguem", Scale = { 1, 1 } }, "Run", 30), 1, "quem não existe não quebra a conta")
	end

	---------------------------------------------------------------- a entrada pela porta: o pé que está no chão fica no lugar enquanto a tela leva o corpo para dentro
	for _, person in LOOK.People do
		local down: { [string]: number }, slid, steps = {}, 0, 0
		for i = 0, 90 do
			local when = 0.9 * i / 90
			local left = math.max(0, 1 - when / INSIDE)
			local body = at(person, "Arrive", math.min(when, 0.9 - 1e-5))
			for _, side in { "Right", "Left" } do
				local low, z = sole(person, body, side)
				local world = z - DEEP * (1 - left * left)
				if low < 0.05 then
					if not down[side] then
						down[side] = world
						steps += 1
					end
					slid = math.max(slid, math.abs(world - down[side]))
				else
					down[side] = nil :: any
				end
			end
		end
		t.check(slid < 0.4, ("%s: o pé escorrega %.2f studs ao entrar pela porta"):format(person.Id, slid))
		t.check(steps >= 3, person.Id .. ": entra pela porta sem dar os passos")
	end

	---------------------------------------------------------------- os golpes: o que bate chega na pessoa em até 0,1 s, vindo de longe, e volta
	for _, person in LOOK.People do
		for _, kind in { "SwingA", "SwingB" } do
			local clip = clipOf(person, kind)
			local function strike(when: number): { V }
				local body = at(person, kind, when)
				if BLOWS[person.Id] then
					local list = {}
					for i, row in BLOWS[person.Id][kind] do
						list[i] = spot(person, body, row[1], row[2])
					end
					return list
				end
				return weapon(person, body)
			end
			-- (a pessoa está na frente dele, a uns 3 studs, e é da altura do peito ao topo da cabeça)
			local function reach(when: number): boolean
				for _, p in strike(when) do
					if p[3] < -1.55 - 0.35 * person.Scale[1] and math.abs(p[1]) < 0.95 and p[2] > 1.2 and p[2] < 5.4 then
						return true
					end
				end
				return false
			end
			local first: number?, start = nil, strike(0)
			for i = 0, 20 do
				if not first and reach(0.1 * i / 20) then
					first = 0.1 * i / 20
				end
			end
			t.check(first ~= nil, ("%s%s: o golpe não chega na pessoa em 0,1 s"):format(person.Id, kind))
			t.check(first == nil or first > 0.01, ("%s%s: o golpe já começa dentro da pessoa"):format(person.Id, kind))
			local most = 0
			for i, p in strike(0.08) do
				most = math.max(most, far(p, start[i]))
			end
			t.check(most > (if BLOWS[person.Id] then 1 else 2), ("%s%s: o golpe não tem embalo (%.1f studs)"):format(person.Id, kind, most))
			t.check(clip.In <= 0.05, person.Id .. kind .. ": demora a entrar")
		end
	end

	---------------------------------------------------------------- a arma não atravessa a própria cabeça, e a outra mão encosta na testa sem entrar nela
	local function sunken(person: any, body: { [string]: CF }, p: V): number
		local c = point(body.Head, { 0, 3.4 * person.Scale[1] + 0.72 * person.Head, 0 })
		return 0.6 * person.Head - far(p, c)
	end
	for _, person in LOOK.People do
		for kind in KINDS do
			local clip = clipOf(person, kind)
			local inside, worst, sunk = 0, 0, 0
			each(person, kind, 80, function(body)
				local list, most = weapon(person, body), 0
				-- (o meio do caminho entre o cabo e cada ponto também conta)
				for k = 1, #list do
					for _, f in { 0.35, 0.7, 1 } do
						local a, b = list[1], list[k]
						most = math.max(most, sunken(person, body, { a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f }))
					end
				end
				inside += if most > 0.16 then 1 else 0
				worst = math.max(worst, most)
				sunk = math.max(sunk, sunken(person, body, palm(person, body, "Left")))
			end)
			t.check(inside <= (if clip.Looped then 0 else 4), ("%s%s: a arma entra %.2f na cabeça, em %d de 81 quadros"):format(person.Id, kind, worst, inside))
			t.check(sunk < 0.2, ("%s%s: a mão esquerda entra %.2f na cabeça"):format(person.Id, kind, sunk))
		end
	end

	---------------------------------------------------------------- por cima de quem caiu: olha para o chão na frente dele até a hora de jogar para fora (0,9 s) e mais um pouco
	for _, person in LOOK.People do
		each(person, "Gloat", 60, function(body, when)
			if when > 0.3 and when < 1.4 then
				local eye, way = point(body.Head, { 0, 3.4 * person.Scale[1] + 0.8 * person.Head, 0 }), gaze(body)
				local reach = if way[2] < -0.05 then eye[2] / -way[2] else 99
				local x, z = eye[1] + way[1] * reach, eye[3] + way[3] * reach
				t.check(z < -1 and z > -9 and math.abs(x) < 2.5, ("%s: em %.2f s do Gloat ele não olha para o chão (%.1f, %.1f)"):format(person.Id, when, x, z))
			end
		end)
	end

	---------------------------------------------------------------- na porta, depois de jogar alguém: limpa a mão, dá tchau com ela no alto e para, satisfeito
	for _, person in LOOK.People do
		-- quantas vezes a mão muda de rumo (de lado ou de altura) entre a e b
		local function rubs(side: string, a: number, b: number, axis: number): number
			local turns, last, way = 0, nil :: number?, 0
			for i = 0, 40 do
				local p = palm(person, at(person, "Dust", a + (b - a) * i / 40), side)[axis]
				local step = p - (last or p)
				if math.abs(step) > 0.004 then
					local now = if step > 0 then 1 else -1
					turns += if way ~= 0 and now ~= way then 1 else 0
					way = now
				end
				last = p
			end
			return turns
		end
		local clean = math.max(rubs("Left", 0.05, 0.5, 1), rubs("Left", 0.05, 0.5, 2), rubs("Right", 0.05, 0.5, 1), rubs("Right", 0.05, 0.5, 2))
		t.check(clean >= 2, person.Id .. ": não limpa as mãos")
		local shoulder, waved = 3 * person.Scale[1], false
		for _, side in { "Left", "Right" } do
			local high = palm(person, at(person, "Dust", 0.9), side)[2] > shoulder
			waved = waved or (high and rubs(side, 0.62, 1.2, 1) >= 2)
		end
		t.check(waved, person.Id .. ": não dá tchau")
		for _, side in { "Left", "Right" } do
			local a, b = palm(person, at(person, "Dust", 1.6), side), palm(person, at(person, "Dust", 1.69), side)
			t.check(far(a, b) < 0.25, person.Id .. ": acaba a limpeza ainda se mexendo")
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
	t.check(math.abs(KeeperClips.FallTime - 0.7) < 1e-6, "o tombo dura 0,7 s")
	for _, person in LOOK.People do
		local id = person.Id
		local fall, up = clipOf(person, "Fall"), clipOf(person, "Up")
		t.check(fall.HoldFrom > KeeperClips.FallTime and fall.HoldAt > fall.HoldFrom and fall.HoldAt <= fall.Length + 1e-6, id .. ": o Fall espera no tonto")
		local a, b = BodyClips.Sample(fall, fall.HoldFrom, {}), BodyClips.Sample(fall, fall.HoldAt - 1e-4, {})
		local jump, joint = gap(BodyClips.Sample(fall, fall.Length - 1e-4, {}), BodyClips.Sample(up, 0, {}))
		t.check(jump < 40, ("%s: do tonto para o levantar, %s pula %.0f graus"):format(id, joint, jump))
		t.check(gap(a, b) > 4, id .. ": tonto parado")
		-- sentado: o quadril baixo; em pé no fim do Up
		local low, stood = at(person, "Fall", fall.HoldFrom + 0.3), at(person, "Up", up.Length - 1e-4)
		t.check(spot(person, low, "LowerTorso", { 0, 1.9, 0 })[2] < 0.75 * person.Scale[1], id .. ": tonto em pé")
		t.check(spot(person, stood, "LowerTorso", { 0, 1.9, 0 })[2] > 1.7 * person.Scale[1], id .. ": o Up não levanta")
		-- quem manda em quem: a pancada por cima do golpe, o golpe por cima do andar, o andar por cima da mania
		local p = function(kind: string): number
			return clipOf(person, kind).Priority
		end
		t.check(p("Idle") < p("Walk") and p("Walk") == p("Run") and p("Run") < p("SwingA") and p("SwingA") == p("SwingB") and p("SwingB") < p("Hit"), id .. ": a ordem dos clipes")
		t.check(p("Alert") > p("Run") and p("Alert") < p("Hit") and p("Tired") < p("Hit") and p("Fall") == p("Hit") and p("Up") == p("Hit"), id .. ": a ordem dos clipes")
		t.check(p("Arrive") > p("Walk") and p("Dust") > p("Walk") and p("Gloat") > p("Run"), id .. ": a ordem dos clipes")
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

	---------------------------------------------------------------- o punho da arma não se quebra: o ângulo entre o antebraço e a mão (o giro do antebraço em volta dele mesmo não conta)
	for _, person in LOOK.People do
		for kind in KINDS do
			local sum, most, when = 0, 0, 0
			each(person, kind, 40, function(body, now)
				local a, b = body.RightLowerArm.r, body.RightHand.r
				local fold = math.deg(math.acos(math.clamp(a[2] * b[2] + a[5] * b[5] + a[8] * b[8], -1, 1)))
				sum += fold / 41
				if fold > most then
					most, when = fold, now
				end
			end)
			t.check(sum < 85, ("%s%s: o punho direito dobra %.0f graus na média"):format(person.Id, kind, sum))
			t.check(most < 135, ("%s%s em %.2f: o punho direito dobra %.0f graus"):format(person.Id, kind, when, most))
		end
	end

	---------------------------------------------------------------- um não se mexe como o outro, e os dois golpes de cada um não são o mesmo
	local function differ(a: any, b: any): number
		local sum = 0
		for step = 0, 15 do
			sum += (gap(BodyClips.Sample(a, a.Length * step / 16, {}), BodyClips.Sample(b, b.Length * step / 16, {})))
		end
		return sum / 16
	end
	for _, kind in OWN do
		for i, one in LOOK.People do
			for k = i + 1, #LOOK.People do
				local two = LOOK.People[k]
				local much = differ(clipOf(one, kind), clipOf(two, kind))
				t.check(much > 30, ("%s: %s e %s se mexem quase igual (%.0f graus)"):format(kind, one.Id, two.Id, much))
			end
		end
	end
	for _, person in LOOK.People do
		t.check(differ(clipOf(person, "SwingA"), clipOf(person, "SwingB")) > 25, person.Id .. ": os dois golpes são o mesmo")
	end

	---------------------------------------------------------------- o pulo do chapéu: pequeno, começa e acaba na cabeça
	for _, person in LOOK.People do
		for kind in KINDS do
			for i = 0, 40 do
				local up, tilt = KeeperClips.Hat(person.Id, kind, i / 40)
				t.check(up >= -1e-6 and up < 0.9 and math.abs(tilt) < 40, person.Id .. kind .. ": o chapéu some da cabeça")
				t.check((i > 0 and i < 40) or (up < 0.02 and math.abs(tilt) < 1), person.Id .. kind .. ": o chapéu não volta para a cabeça")
			end
		end
	end
	t.eq((KeeperClips.Hat("Ninguem", "Run", 0.5)), 0, "quem não existe não tem chapéu")
end
