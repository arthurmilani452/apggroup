--[[
	Os bichos com juntas: o Shared/CritterMoves (as poses) com as juntas do Config.CritterLook, o esqueleto das telas (Shared/CritterRig) e o passeio novo
	do pombo no Shared/CritterRules.
	  - cada estado só escreve em junta que existe, com giro de verdade, e o que é ciclo emenda (o quadro do fim é o do começo);
	  - o pé não patina: enquanto ele está no chão, o ponto que pisa fica parado no mundo, em qualquer velocidade e quando ela muda no meio do passo;
	  - o pé que volta passa por cima do chão, e nenhum afunda;
	  - sem o passeio (Flock.Gait), o bando de hoje continua igual
]]
local roblox = require("@lune/roblox")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

-- onde cada pé pega no chão com o bicho desenhado parado (a ponta do dedo, no do pombo: o calcanhar levanta antes; no gato, a ponta do dedo e o calcanhar)
local SOLES = {
	Pombo = { PeE = { -0.145, 0, -0.17 }, PeD = { 0.145, 0, -0.17 } },
	Caranguejo = {
		Pata1E = { -1.12, 0, -0.23 }, Pata1D = { 1.12, 0, -0.23 }, Pata2E = { -1.12, 0, 0.17 }, Pata2D = { 1.12, 0, 0.17 },
		Pata3E = { -1.12, 0, 0.55 }, Pata3D = { 1.12, 0, 0.55 },
	},
	Cachorro = { CanelaFE = { -0.2, 0, -0.53 }, CanelaFD = { 0.2, 0, -0.53 }, CanelaTE = { -0.21, 0, 0.27 }, CanelaTD = { 0.21, 0, 0.27 } },
	Gato = {
		PataFE = { { -0.115, 0, -0.4665 }, { -0.115, 0, -0.278 } }, PataFD = { { 0.115, 0, -0.4665 }, { 0.115, 0, -0.278 } },
		PataTE = { { -0.135, 0, 0.2395 }, { -0.135, 0, 0.4345 } }, PataTD = { { 0.135, 0, 0.2395 }, { 0.135, 0, 0.4345 } },
	},
}
-- os jeitos de andar de cada um: { estado, speed, studs/s no mais devagar e no mais rápido }
local GAITS = {
	Pombo = { { "Walk", 0, 0.175, 0.35 } },
	Caranguejo = { { "Walk", 1, 1.5, 3.9 } },
	Cachorro = { { "Walk", 1, 0.5, 2.4 }, { "Trot", 0.5, 2, 3.5 }, { "Trot", 1, 3.5, 8 }, { "Trot", 1.6, 9, 12 }, { "Trot", 2, 12, 16 } },
	Gato = { { "Walk", 1, 0.5, 2.2 }, { "Trot", 0.5, 2, 3.5 }, { "Trot", 1, 3.5, 7 }, { "Trot", 1.6, 7, 11 }, { "Trot", 2, 11, 14.5 } },
}
-- para onde o corpo anda no Walk (os outros vão para a frente, -Z) e quantos pés ficam no chão, no mínimo
local WAY = { Caranguejo = { 1, 0 } }
local STAND = { Pombo = 1, Caranguejo = 3, Cachorro = 2, Gato = 2 }
-- os estados e o t de um ciclo (nil = não é ciclo: vai de 0 a 1)
local STATES = {
	Pombo = { Walk = 1, Peck = 0, Look = 0, Fly = 1, Glide = 0 },
	Caranguejo = { Walk = 1, Spin = 1, Stop = 0, Threat = 0 },
	Cachorro = { Walk = 1, Trot = 1, Sit = 0, Scratch = 0 },
	Gato = { Walk = 5, Trot = 5, Sit = 0, Lick = 0 },
	Gaivota = { Flap = 1, Glide = 0 },
	Golfinho = { Leap = 0, Flip = 0 },
	Peixe = { Leap = 0 },
}
-- quem vai por cima de um Walk
local OVER = {
	Pombo = { Peck = true, Look = true }, Caranguejo = { Spin = true, Stop = true, Threat = true }, Cachorro = { Scratch = true }, Gato = { Lick = true }, Gaivota = { Glide = true },
}
local UNDER = { Cachorro = "Sit", Gato = "Sit", Gaivota = "Flap" } -- no lugar do Walk

-- os pontos da sola de um pé (um, ou uma lista)
local function points(sole: { any }): { { number } }
	return if type(sole[1]) == "table" then sole else { sole } :: any
end

-- a ficha da gaivota: o que só uma leva é uma junta dela, e sobra gaivota sem
local function look_ok(look: any): boolean
	for _, j in look.Joints do
		if j.Label == look.Extra then
			return look.OneIn >= 2
		end
	end
	return false
end

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local CM = t.require("ReplicatedStorage/Shared/CritterMoves")
	local CR = t.require("ReplicatedStorage/Shared/CritterRules")
	local Rig = t.require("ReplicatedStorage/Shared/CritterRig")
	local LOOK = Config.CritterLook

	local function fresh(kind: string): { [string]: any }
		local pose = {}
		for _, j in LOOK[kind].Joints do
			pose[j.Label] = CFrame.new()
		end
		return pose
	end

	-- a pose de cada junta no quadro do modelo (a conta da tela)
	local function frames(kind: string, pose: { [string]: any }): { [string]: any }
		local out = {}
		for _, j in LOOK[kind].Joints do
			local at = CFrame.new(j.At[1], j.At[2], j.At[3])
			out[j.Label] = (if j.Parent then out[j.Parent] else CFrame.new()) * at * pose[j.Label] * at:Inverse()
		end
		return out
	end

	local function posed(kind: string, state: string, at: number, speed: number?): { [string]: any }
		local pose = fresh(kind)
		if OVER[kind] and OVER[kind][state] then
			CM.Pose(kind, UNDER[kind] or "Walk", 0.06, if UNDER[kind] then 1 else 0, pose)
		end
		CM.Pose(kind, state, at, speed or 1, pose)
		return pose
	end

	-- mede cada pisada inteira: o quanto o pé andou no mundo desde que pousou. O quadro em que ele já está saindo do chão não conta
	local function treads(): any
		local feet: { [string]: any } = {}
		local w: any = { worst = 0, count = 0, low = 9 }
		function w.step(key: string, p: any, ground: number): boolean
			w.low = math.min(w.low, p.Y - ground)
			if p.Y - ground >= 0.004 then
				feet[key] = nil
				return false
			end
			local b = feet[key]
			if b then
				b.Slid += b.Last
				b.Last = math.sqrt((p.X - b.At.X) ^ 2 + (p.Z - b.At.Z) ^ 2)
				b.At = p
				w.worst = math.max(w.worst, b.Slid)
			else
				feet[key] = { At = p, Slid = 0, Last = 0 }
				w.count += 1
			end
			return true
		end
		return w
	end

	local function gap(a: any, b: any): number
		return (a.Position - b.Position).Magnitude + (a.RightVector - b.RightVector).Magnitude + (a.UpVector - b.UpVector).Magnitude
	end

	for kind, states in STATES do
		local look = LOOK[kind]
		-- as juntas: nome só uma vez, o pai antes do filho
		local known = {}
		for _, j in look.Joints do
			t.check(not known[j.Label], kind .. ": duas juntas " .. j.Label)
			t.check(j.Parent == nil or known[j.Parent], kind .. ": o pai de " .. j.Label .. " vem depois dela")
			known[j.Label] = true
		end
		t.check(type(Config.Models[look.Model]) == "number", kind .. ": " .. look.Model .. " fora do Config.Models")
		-- a gaivota de hoje é de peças simples, feita pela tela: não tem modelo
		t.check(if kind == "Gaivota" then look.Old == nil else (Config.Models[look.Old] or 0) > 0, kind .. ": sem o modelo de hoje")

		-- o esqueleto da tela dá a mesma conta, em qualquer lugar; esticado, os pontos vão junto
		do
			local rig, big = Rig.New(look), Rig.New(look, Vector3.new(1, 1, 1) * 1.5)
			local spot = CFrame.new(3, 4, -5) * CFrame.Angles(0.3, 1.1, -0.2)
			for state in states do
				local pose = posed(kind, state, 0.3)
				local want = frames(kind, pose)
				for label, cf in pose do
					rig.pose[label] = cf
				end
				Rig.Solve(rig, spot)
				for j, spec in look.Joints do
					local place = CFrame.new(0.4, 0.2, -0.3) * CFrame.Angles(0, 0.4, 0)
					local got = rig.frames[j] * Rig.Near(rig, j, place)
					t.check(gap(got, spot * want[spec.Label] * place) < 1e-3, `{kind} {state}: a junta {spec.Label} fora do lugar`)
					t.eq(Rig.Joint(rig, spec.Label .. "_FFFFFF"), j, "a junta da peça")
					local tall = if string.sub(spec.Label, 1, 2) == "Pe" then 1 else 1.5
					t.check((big.at[j] - Vector3.new(1.5 * spec.At[1], tall * spec.At[2], 1.5 * spec.At[3])).Magnitude < 1e-4, "o ponto esticado")
				end
			end
			t.eq(Rig.Joint(rig, "Nada_FFFFFF"), 0, "peça sem junta")
			t.check(gap(Rig.Near(rig, 0, spot), spot) < 1e-6, "sem junta, o lugar é o do bicho")
		end

		for state, loop in states do
			t.check(CM.Has(kind, state), kind .. " não sabe " .. state)
			local last = nil
			for i = 0, 120 do
				local u = i / 120
				local pose = posed(kind, state, u)
				for label, cf in pose do
					t.check(known[label], `{kind} {state}: junta desconhecida {label}`)
					local p = cf.Position
					t.check(p.X == p.X and p.Magnitude < 2.5 and math.abs(cf.RightVector.Magnitude - 1) < 1e-3, `{kind} {state} {u}: {label} torto`)
				end
				-- sem pulo: de um quadro para o outro nada vai longe (um ciclo tem 120 quadros aqui)
				if last then
					for label, cf in pose do
						t.check(gap(cf, last[label]) < 0.55, `{kind} {state} {u}: {label} pula ({gap(cf, last[label])})`)
					end
				end
				last = pose
			end
			if loop > 0 then
				local a, b = posed(kind, state, 0.37), posed(kind, state, 0.37 + loop)
				for label in a do
					t.check(gap(a[label], b[label]) < 1e-3, `{kind} {state}: {label} não emenda`)
				end
			end
		end

		-- o pé não patina: anda reto, mudando de velocidade no meio, e o pé que está no chão não sai do lugar
		for _, gait in GAITS[kind] or {} do
			do
				local state, push, slow, fast = gait[1], gait[2], gait[3], gait[4]
				local way = WAY[kind] or { 0, -1 }
				local stride = CM.Stride(kind, state, push)
				local walked, down, before = 0, {}, {}
				local pose = fresh(kind)
				-- quem rola do calcanhar para o dedo pisa pouco tempo em cada ponto: essa conta vai de 120 em 120 avos de segundo
				local fine = if kind == "Gato" then 4 else 1
				for i = 1, 1200 * fine do
					local speed = slow + (fast - slow) * (0.5 + 0.5 * math.sin(i / 37 / fine))
					walked += speed / 30 / fine
					CM.Pose(kind, state, walked / stride, push, pose)
					local at = frames(kind, pose)
					local touching = 0
					for label, sole in SOLES[kind] do
						local steps, held = false, false
						for k, point in points(sole) do
							local p = at[label] * Vector3.new(point[1], point[2], point[3])
							local x, y, z = p.X + way[1] * walked, p.Y, p.Z + way[2] * walked
							t.check(y > -0.02, `{kind} {state} {push}: {label} afunda {y}`)
							local ground, key = y < 0.004 / fine ^ 2, label .. k
							steps = steps or ground
							if ground and before[key] then
								local slip = math.sqrt((x - before[key][1]) ^ 2 + (z - before[key][2]) ^ 2)
								t.check(slip < (if push > 1.5 then 0.02 else 0.012) / fine, `{kind} {state} {push}: {label} patina {slip} no quadro {i}`)
								held = true
							end
							before[key] = if ground then { x, z } else nil
						end
						touching += if steps then 1 else 0
						down[label] = (down[label] or 0) + if held then 1 else 0
					end
					t.check(touching >= STAND[kind] or state == "Trot", `{kind} {state}: só {touching} pés no chão no quadro {i}`)
				end
				for label in SOLES[kind] do
					t.check((down[label] or 0) > (if state == "Trot" then 100 else 300), `{kind} {state} {push}: {label} quase não pisa ({down[label]})`)
				end
			end
		end
	end

	---------------------------------------------------------------------
	-- o pombo
	---------------------------------------------------------------------
	local P = Config.Critters.Pigeons
	local gait = LOOK.Pombo.Gait
	t.eq(gait.Stride, CM.Stride("Pombo", "Walk"), "o passo do passeio é o do movimento")

	-- a bicada chega no chão, e quem desce é o pescoço
	local BEAK, TAIL = Vector3.new(0, 1.21, -0.82), Vector3.new(0, 0.6, 0.98)
	local lowest, dips, wasDown = 9, 0, false
	for i = 0, 300 do
		local at = frames("Pombo", posed("Pombo", "Peck", i / 300))
		local beak = (at.Cabeca * BEAK).Y
		lowest = math.min(lowest, beak)
		if beak < 0.12 and not wasDown then
			dips += 1
		end
		wasDown = beak < 0.12
		t.check((at.Corpo * TAIL).Y < 1.35, "o rabo sobe demais na bicada")
	end
	t.check(lowest > -0.03 and lowest < 0.06, "a ponta do bico no chão: " .. lowest)
	t.eq(dips, 3, "três bicadas")

	-- a cabeça vai e vem duas vezes por passo, e a estocada é mais rápida que a volta
	local forward, back = 0, 0
	local lastZ = posed("Pombo", "Walk", 0).Cabeca.Position.Z
	for i = 1, 400 do
		local z = posed("Pombo", "Walk", i / 400).Cabeca.Position.Z
		if z < lastZ then
			forward += 1
		else
			back += 1
		end
		lastZ = z
	end
	t.check(forward > 100 and forward < 0.42 * 400 and back > forward, "a estocada da cabeça: " .. forward)

	-- a asa: fechada fica onde foi desenhada; aberta, a ponta vai para o lado, e a esquerda é o espelho da direita
	local TIP = Vector3.new(0.11, 0.62, 0.88)
	local shut = frames("Pombo", posed("Pombo", "Fly", 0.4, 0))
	t.check((shut.AsaD * TIP - TIP).Magnitude < 1e-4, "asa fechada fora do lugar")
	for i = 0, 20 do
		local open = frames("Pombo", posed("Pombo", "Fly", i / 20, 1))
		local right = open.AsaD * TIP
		local left = open.AsaE * Vector3.new(-TIP.X, TIP.Y, TIP.Z)
		t.check(right.X > 0.6 and math.abs(right.X + left.X) < 1e-4 and math.abs(right.Y - left.Y) < 1e-4 and math.abs(right.Z - left.Z) < 1e-4, "a asa aberta")
	end

	-- o passeio: na mesma volta de hoje, sem correr mais que hoje, e parando sempre com os dois pés no chão
	local area = { X = 10, Y = 1, Z = -20, HalfX = 6, HalfZ = 5, Yaw = 0.4 }
	for index = 1, 3 do
		local f, old = CR.Flock(area, P.PerFlock, index, P), CR.Flock(area, P.PerFlock, index, P)
		f.Gait = gait
		for i, b in f.Birds do
			local seen: { [string]: number } = {}
			local x, _, z = CR.Pigeon(f, i, 0, P)
			local _, _, step0 = CR.PigeonAct(f, i, 0, P)
			for k = 1, 30 * 60 do
				local now = k / 30
				local nx, _, nz, yaw = CR.Pigeon(f, i, now, P)
				local act, u, step = CR.PigeonAct(f, i, now, P)
				seen[act] = (seen[act] or 0) + 1
				t.check(CR.Inside(area, nx, nz, P.Body), "o pombo sai do lugar")
				local moved = math.sqrt((nx - x) ^ 2 + (nz - z) ^ 2)
				t.check(moved * 30 < P.Wander * P.WanderSpeed[2] * 1.35, "o pombo corre: " .. moved * 30)
				-- o passo é o chão andado (a volta é redonda: a corda é um pouco menor que o arco)
				t.check(math.abs((step - step0) * gait.Stride - moved) < 0.002, "o passo não é o chão andado")
				if moved > 1e-3 then
					-- anda para onde olha
					t.check(-math.sin(yaw) * (nx - x) - math.cos(yaw) * (nz - z) > 0.9 * moved, "o pombo anda de lado")
				end
				if act ~= "Walk" then
					t.check(moved < 0.002 and u >= 0 and u <= 1, "parado, ele não anda")
					local rest = (step - gait.Rest) * 2
					t.check(math.abs(rest - math.floor(rest + 0.5)) < 1e-6, "parou no meio do passo")
				end
				x, z, step0 = nx, nz, step
			end
			t.check((seen.Walk or 0) > 900 and (seen.Peck or 0) > 60, "anda e bica")
			t.check(math.abs(b.Turn) == math.abs(old.Birds[i].Turn), "a velocidade de hoje")
		end
		t.check(old.Gait == nil, "sem o modelo novo, o passeio de sempre")
	end
	-- parado, os dois pés no chão
	for _, step in { gait.Rest, gait.Rest + 0.5 } do
		local at = frames("Pombo", posed("Pombo", "Walk", step))
		for label, sole in SOLES.Pombo do
			t.check(math.abs((at[label] * Vector3.new(sole[1], sole[2], sole[3])).Y) < 1e-3, "o pé no ar na parada")
		end
		t.check(at.Cabeca.Position.Magnitude < 0.12, "a cabeça no meio do vai e vem na parada")
	end
	-- andando na volta dele (apertada: num passo inteiro ele vira 41 graus), parando e bicando: o pé que pisou fica onde pisou até sair do chão, em qualquer
	-- ritmo de quadro. O gordo, de pés mais afastados, pode raspar um pouco
	for _, fps in { 60, 30, 20 } do
		for _, wide in { 1, LOOK.Pombo.Fat.Size[1] } do
			local f = CR.Flock(area, P.PerFlock, 2, P)
			f.Gait = gait
			for i in f.Birds do
				local rig = Rig.New(LOOK.Pombo, Vector3.new(wide, 1, 1))
				local walk = treads()
				for k = 1, fps * 40 do
					local x, y, z, yaw = CR.Pigeon(f, i, k / fps, P)
					local act, u, step, turn = CR.PigeonAct(f, i, k / fps, P)
					CM.Pose("Pombo", "Walk", step, turn, rig.pose)
					if act ~= "Walk" then
						CM.Pose("Pombo", act, u, 0, rig.pose)
					end
					Rig.Solve(rig, CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0))
					for label, sole in SOLES.Pombo do
						local j = Rig.Joint(rig, label .. "_X")
						local at = LOOK.Pombo.Joints[j].At
						walk.step(label, rig.frames[j] * (Vector3.new(sole[1], sole[2], sole[3]) - Vector3.new(at[1], at[2], at[3])), y)
					end
				end
				t.check(walk.worst < (if wide > 1 then 0.025 else 0.004), `o pombo {i} (largo {wide}, {fps} quadros/s) patina {walk.worst} numa pisada`)
				t.check(walk.count > 25, "quase não pisa: " .. walk.count)
			end
		end
	end
	-- no ar: batendo as asas, e planando de vez em quando só lá no alto
	local f = CR.Flock(area, P.PerFlock, 1, P)
	f.Gait = gait
	local acts: { [string]: number } = {}
	for k = 1, 30 * 12 do
		CR.FlockStep(f, { { area.X, area.Y, area.Z } }, k / 30, 1 / 30, P)
		if f.U > 0 then
			local act, _, _, open = CR.PigeonAct(f, 2, k / 30, P)
			acts[f.Mode .. act] = (acts[f.Mode .. act] or 0) + 1
			t.check(open > 0 and open <= 1 and (f.U < 0.2 or open == 1), "a asa abre")
		end
	end
	t.check((acts.fogeFly or 0) > 20 and acts.fogeGlide == nil and (acts.longeFly or 0) > 60 and (acts.longeGlide or 0) > 40, "o voo")

	---------------------------------------------------------------------
	-- o caranguejo
	---------------------------------------------------------------------
	local K, shy = Config.Critters.Crabs, LOOK.Caranguejo.Shy
	local TOP = Vector3.new(0.6, 0.7, -1.4) -- a ponta da garra grande, desenhada
	t.check((frames("Caranguejo", posed("Caranguejo", "Threat", 0.2, 1)).GarraD * TOP).Y > 1.5, "a garra sobe na ameaça")
	t.check((frames("Caranguejo", posed("Caranguejo", "Stop", 1.2, 1)).GarraD * TOP).Y < 1.35, "a garra fica baixa quando ele está calmo")
	-- as duas garras abrem e fecham
	for _, finger in { "DedoE", "DedoD" } do
		local low_, high = 9, -9
		for i = 0, 200 do
			local _, y = posed("Caranguejo", "Stop", i / 20, 1)[finger]:ToEulerAnglesXYZ()
			local x = posed("Caranguejo", "Stop", i / 20, 1)[finger]:ToEulerAnglesXYZ()
			low_, high = math.min(low_, x), math.max(high, x)
			t.check(math.abs(y) < 1e-3, "o dedo só abre e fecha")
		end
		t.check(high - low_ > math.rad(25), finger .. " não abre")
	end
	-- parado, nenhuma pata fica no ar, em qualquer ponto do passo
	for i = 0, 40 do
		local pose = fresh("Caranguejo")
		CM.Pose("Caranguejo", "Walk", i / 40, 0, pose)
		local at = frames("Caranguejo", pose)
		for label, sole in SOLES.Caranguejo do
			t.check(math.abs((at[label] * Vector3.new(sole[1], sole[2], sole[3])).Y) < 1e-3, "pata no ar com ele parado")
		end
	end
	-- as pupilas vão para o lado de quem chega e não saem do branco
	for _, yaw in { -3, -1, -0.4, 0, 0.4, 1, 3 } do
		local pose = posed("Caranguejo", "Stop", 0, 1)
		CM.Gaze("Caranguejo", yaw, 1, pose)
		local x = pose.Olhos.Position.X
		t.check(math.abs(x) <= 0.071 and (yaw == 0 or x * yaw < 0), "o olhar para " .. yaw)
	end

	-- o susto: só de perto; garras para cima, corre de lado sem sair da areia e de olho na pessoa, e se acalma quando ela vai embora
	local sand = { X = -30, Y = 2, Z = 40, HalfX = 9, HalfZ = 6, Yaw = 0.7 }
	local function rand(a: number, b: number): number
		return (a + b) / 2
	end
	for seed = 1, 6 do
		local c = CR.Crabs(sand, 1, seed, K)[1]
		local x, _, z = CR.CrabStep(c, sand, 0, rand, K)
		local seen, gaze = CR.CrabShy(c, sand, { { x + 5.3, 5, z } }, 1 / 30, shy)
		t.check(seen and (c.Fear or 0) == 0 and not c.Scared, "a 5,3 studs ele só olha")
		seen = CR.CrabShy(c, sand, { { x + 20, 5, z } }, 1 / 30, shy)
		t.check(not seen, "a 20 studs ele nem olha")
		CR.CrabShy(c, sand, { { x + 1, 12, z } }, 1 / 30, shy)
		t.check(not c.Scared, "quem passa por cima não assusta")
		local px, pz = x + 3, z + 1
		local ran, sideways, looks, inside = 0, true, 0, true
		for k = 1, 30 * 6 do
			_, gaze = CR.CrabShy(c, sand, { { px, 5, pz } }, 1 / 30, shy)
			local nx, _, nz, yaw = CR.CrabStep(c, sand, 1 / 30, rand, K)
			local dx, dz = nx - x, nz - z
			local d = math.sqrt(dx * dx + dz * dz)
			ran += d
			sideways = sideways and math.abs(-math.sin(yaw) * dx - math.cos(yaw) * dz) < 0.02 + 0.1 * d
			inside = inside and CR.Inside(sand, nx, nz, 0)
			t.check(d * 30 < K.Speed[2] * shy.Run + 0.01, "corre demais: " .. d * 30)
			if k > 30 and math.abs(gaze) < math.rad(shy.Off + 25) then
				looks += 1
			end
			if k == 10 then
				t.check(c.Fear == 1, "as garras já subiram")
			end
			x, z = nx, nz
			-- a pessoa vai atrás dele
			px, pz = px + math.clamp(x + 2.5 - px, -0.1, 0.1), pz + math.clamp(z - pz, -0.1, 0.1)
		end
		t.check(ran > 6 and sideways and inside, `foge de lado, na areia ({ran}, {sideways}, {inside})`)
		t.check(looks > 100, "de cara para a pessoa: " .. looks)
		for _ = 1, 30 * 3 do
			CR.CrabShy(c, sand, { { x + 40, 5, z } }, 1 / 30, shy)
			CR.CrabStep(c, sand, 1 / 30, rand, K)
		end
		t.check(c.Fear == 0 and not c.Scared and c.Hurry == nil, "calmo de novo")
	end
	-- encurralado num canto da areia, com a pessoa parada ali: em vez de ficar batendo de uma beira na outra, encara ela, de garras no alto, e de vez em
	-- quando corre para o outro lado
	for seed = 1, 4 do
		local c = CR.Crabs(sand, 1, seed, K)[1]
		c.U, c.V = (if seed % 2 == 0 then 1 else -1) * (sand.HalfX - K.Radius - 0.6), (if seed > 2 then 1 else -1) * (sand.HalfZ - K.Radius - 0.6)
		local px, _, pz = CR.CrabStep({ U = c.U * 0.7, V = c.V * 0.55, Yaw = 0, Wait = 1 } :: any, sand, 0, rand, K)
		local swaps, stands, faces, dir = 0, 0, 0, c.Dir
		for k = 1, 60 * 10 do
			local _, gaze = CR.CrabShy(c, sand, { { px, 5, pz } }, 1 / 60, shy)
			local _, _, _, _, moving = CR.CrabStep(c, sand, 1 / 60, rand, K)
			if k > 60 then
				swaps += if c.Dir ~= dir then 1 else 0
				stands += if moving then 0 else 1
				faces += if not moving and c.Fear == 1 and math.abs(gaze) < math.rad(shy.Off + 5) then 1 else 0
			end
			dir = c.Dir
		end
		t.check(swaps >= 4 and swaps <= 12, `encurralado, troca de lado {swaps} vezes em 9 s`)
		t.check(stands > 5 * 60 and faces > 0.6 * stands, `encurralado, fica parado {stands} quadros, e encara em {faces}`)
	end
	-- passeando, parando, virando no lugar, no susto, fugindo e encurralado: ele nunca vira de uma vez, e a pata que está no chão fica onde pisou, em qualquer
	-- ritmo de quadro (o último é o de um celular engasgando)
	local hips = {}
	for _, j in LOOK.Caranguejo.Joints do
		hips[j.Label] = Vector3.new(j.At[1], j.At[2], j.At[3])
	end
	for case, rate in { 60, 30, 0 } do
		for seed = 1, 6 do
			local dice_ = 1000 + 77 * seed
			local function dice(a: number, b: number): number
				dice_ = (dice_ * 9301 + 49297) % 233280
				return a + (b - a) * dice_ / 233280
			end
			local c = CR.Crabs(sand, 1, seed, K)[1]
			local pose = fresh("Caranguejo")
			local walk = treads()
			local go, now, spots, turned, many, few, reach = 0, 0, 0, 0, 0, 0, 0
			local last: number? = nil
			local px, pz = 0, 0
			while now < 60 do
				local dt = if rate > 0 then 1 / rate elseif dice(0, 1) < 0.04 then 1 / 12 elseif dice(0, 1) < 0.3 then 1 / 30 else 1 / 60
				now, many = now + dt, many + 1
				local chased = now % 20 > 15 -- a cada 20 s, 5 s de alguém em cima dele: andando atrás, ou parado no canto dele (nos dois últimos)
				local x0, z0 = c.U, c.V
				CR.CrabShy(c, sand, if chased then { { px, 5, pz } } else {}, dt, shy)
				local x, y, z, yaw, moving = CR.CrabStep(c, sand, dt, dice, K)
				if seed < 5 or not chased then
					px, pz = x + 3 * math.cos(now / 6.7), z + 3 * math.sin(now / 6.7)
				end
				local face = CR.CrabFace(c, yaw, dt, LOOK.Caranguejo)
				go += math.clamp((if moving then 1 else 0) - go, -7 * dt, 20 * dt)
				CM.Pose("Caranguejo", "Walk", (c.Went or 0) / CM.Stride("Caranguejo", "Walk"), go, pose)
				CM.Pose("Caranguejo", "Spin", (c.Spun or 0) / CM.Stride("Caranguejo", "Spin"), c.Spin or 0, pose)
				CM.Tread(c, x, z, face, dt, pose)
				local spun = if last then math.abs((face - last + math.pi) % (2 * math.pi) - math.pi) else 0
				last = face
				t.check(spun <= 1.3 * math.rad(shy.Turn) * dt + 1e-6, `vira {math.deg(spun)} graus num quadro só`)
				t.check(c.Wait > 0 or math.abs((face - yaw + math.pi) % (2 * math.pi) - math.pi) < 1e-3 or c.Scared or chased, "anda sem ter acabado de virar")
				turned += spun
				spots += if spun > 1e-4 and x0 == c.U and z0 == c.V then 1 else 0
				local at = frames("Caranguejo", pose)
				local world = CFrame.new(x, y, z) * CFrame.Angles(0, face, 0)
				local touching = 0
				for label, sole in SOLES.Caranguejo do
					local toe = Vector3.new(sole[1], sole[2], sole[3])
					local p = at[label] * toe
					reach = math.max(reach, (p - hips[label]).Magnitude - (toe - hips[label]).Magnitude)
					touching += if walk.step(label, world * p, y) then 1 else 0
				end
				few += if touching == 0 then 1 else 0
			end
			t.check(walk.worst < 0.004, `o caranguejo {seed} (ritmo {case}) patina {walk.worst} numa pisada`)
			t.check(walk.low > -1e-3, `afunda {walk.low}`)
			t.check(reach < 0.22, `a pata sai {reach} do casco`)
			t.check(turned > math.rad(300) and spots * 60 / many > 1 and walk.count > 60, `virou {math.deg(turned)} graus, {spots} quadros no lugar, {walk.count} pisadas`)
			t.check(few < many / 50, `em {few} de {many} quadros ele não tem pata nenhuma no chão`) -- só correndo de medo, e virando
		end
	end
	-- c.Went é o que ele andou de lado, com o sinal do lado
	do
		local c = CR.Crabs(sand, 1, 3, K)[1]
		c.Wait, c.Left = 0, 5
		local x, _, z = CR.CrabStep(c, sand, 0, rand, K)
		local went = c.Went or 0
		local nx, _, nz, yaw = CR.CrabStep(c, sand, 0.1, rand, K)
		local right = math.cos(yaw) * (nx - x) - math.sin(yaw) * (nz - z)
		t.check(math.abs((c.Went or 0) - went - right) < 1e-6 and math.abs(right) > 0.05, "o Went")
	end

	---------------------------------------------------------------------
	-- o cachorro e o gato
	---------------------------------------------------------------------
	local function lowOf(kind: string, at: { [string]: any }, label: string): any
		local sole = points(SOLES[kind][label])[1]
		return at[label] * Vector3.new(sole[1], sole[2], sole[3])
	end
	-- parado de pé é o fim do passo, do trote e o começo do sentar: nada pula na troca
	for _, kind in { "Cachorro", "Gato" } do
		for _, pair in { { "Walk", 0, "Sit", 0 }, { "Walk", 1, "Trot", 0 } } do
			local a, b = posed(kind, pair[1], 0.3, pair[2]), posed(kind, pair[3], 0.3, pair[4])
			for label in a do
				t.check(gap(a[label], b[label]) < 0.03, `{kind}: {pair[1]} {pair[2]} e {pair[3]} {pair[4]}: {label} pula {gap(a[label], b[label])}`)
			end
		end
	end
	-- o joelho está sempre preso na coxa e dobra: a canela vai mais que a coxa
	do
		local low_, high = 9, -9
		for i = 0, 100 do
			local bend = posed("Cachorro", "Trot", i / 100, 1).CanelaFE:ToEulerAnglesXYZ()
			low_, high = math.min(low_, bend), math.max(high, bend)
		end
		t.check(high - low_ > math.rad(35), "o joelho não dobra: " .. math.deg(high - low_))
	end
	-- sentado: a pata da frente não sai do lugar, o bumbum quase no chão, e a cabeça na altura de quem está de pé
	do
		local sit = frames("Cachorro", posed("Cachorro", "Sit", 0, 1))
		for _, label in { "CanelaFE", "CanelaFD" } do
			local p, sole = lowOf("Cachorro", sit, label), SOLES.Cachorro[label]
			t.check((p - Vector3.new(sole[1], sole[2], sole[3])).Magnitude < 1e-3, "a pata da frente anda ao sentar")
		end
		local rump = sit.Corpo * Vector3.new(0, 0.72, 0.48)
		t.check(rump.Y > 0 and rump.Y < 0.25, "o bumbum a " .. rump.Y)
		local nose = sit.Cabeca * Vector3.new(0, 1.475, -1.3)
		t.check(nose.Y > 1.3 and nose.Y < 1.6, "o nariz a " .. nose.Y)
		-- coçando, a ponta da pata esquerda de trás chega na orelha esquerda
		local near_ = 9
		for i = 20, 80 do
			local at = frames("Cachorro", posed("Cachorro", "Scratch", i / 100, 1))
			near_ = math.min(near_, (lowOf("Cachorro", at, "CanelaTE") - at.Orelhas * Vector3.new(-0.46, 1.2, -0.72)).Magnitude)
		end
		t.check(near_ < 0.35, "a pata não chega na orelha: " .. near_)
	end
	-- o gato: sentado, a pata da frente também fica; lambendo, a ponta da direita chega na boca e depois na cara, e a esquerda continua no chão; e ele anda
	-- de nariz em pé
	do
		local sit = frames("Gato", posed("Gato", "Sit", 0, 1))
		for _, label in { "PataFE", "PataFD" } do
			local sole = points(SOLES.Gato[label])[1]
			t.check((lowOf("Gato", sit, label) - Vector3.new(sole[1], sole[2], sole[3])).Magnitude < 0.02, "a pata da frente anda ao sentar")
		end
		local rump = sit.Corpo * Vector3.new(0, 0.62, 0.45)
		t.check(rump.Y > -0.02 and rump.Y < 0.2, "o bumbum do gato a " .. rump.Y)
		local mouth, face = 9, 9
		for i = 20, 80 do
			local at = frames("Gato", posed("Gato", "Lick", i / 100, 1))
			local paw = lowOf("Gato", at, "PataFD")
			mouth = math.min(mouth, (paw - at.Cabeca * Vector3.new(0, 1.06, -0.9)).Magnitude)
			face = math.min(face, (paw - at.Cabeca * Vector3.new(0.17, 1.26, -0.88)).Magnitude)
			t.check((lowOf("Gato", at, "PataFE") - lowOf("Gato", sit, "PataFE")).Magnitude < 0.02, "a outra pata fica no chão")
		end
		t.check(mouth < 0.2 and face < 0.2, `a pata não chega na boca ({mouth}) ou na cara ({face})`)
		for i = 0, 40 do
			local at = frames("Gato", posed("Gato", "Walk", i / 40, 1))
			t.check((at.Cabeca * Vector3.new(0, 1.16, -0.96)).Y > 1.18, "o nariz em pé")
		end
	end

	-- a gaivota: as duas asas iguais, o pulso dobra na subida e estica na descida, a cabeça quase não mexe batendo, e com tudo em 0 ela plana parada
	do
		local WRIST, TIP = Vector3.new(1.5, 0.14, -0.5), Vector3.new(3.3, 0.14, 0.46) -- o pulso, na beirada da frente, e a ponta da asa
		local EYE = Vector3.new(0, 0.44, -1.4)
		local top, floor, bent, open = -9, 9, 0, 9
		local still = frames("Gaivota", posed("Gaivota", "Flap", 0, 0))
		for i = 0, 40 do
			local u = i / 40
			local at = frames("Gaivota", posed("Gaivota", "Flap", u, 1))
			local right, left = at.PontaD * TIP, at.PontaE * Vector3.new(-TIP.X, TIP.Y, TIP.Z)
			t.check((right - Vector3.new(-left.X, left.Y, left.Z)).Magnitude < 1e-4, "as asas não batem juntas")
			top, floor = math.max(top, right.Y), math.min(floor, right.Y)
			-- o quanto a mão está dobrada para baixo em relação ao braço, no meio da subida e no meio da descida
			local arm, hand = at.AsaD.RightVector, at.PontaD.RightVector
			local fold = math.deg(math.acos(math.clamp(arm:Dot(hand), -1, 1)))
			if u < 0.05 then
				bent = math.max(bent, fold)
			elseif math.abs(u - 0.5) < 0.03 then
				open = math.min(open, fold)
			end
			t.check((at.Cabeca * EYE - EYE).Magnitude < 0.12, "a cabeça sacode com a asa")
			t.check((at.AsaD * WRIST - at.PontaD * WRIST).Magnitude < 1e-3, "a mão solta do braço")
			-- parada: nem a batida nem o relógio mexem em nada
			local rest = frames("Gaivota", posed("Gaivota", "Flap", u, 0))
			local pose = posed("Gaivota", "Flap", u, 0)
			CM.Pose("Gaivota", "Glide", 9 * u, 0, pose)
			local calm_ = frames("Gaivota", pose)
			for label in still do
				t.check(gap(rest[label], still[label]) < 1e-4 and gap(calm_[label], still[label]) < 1e-4, "planando parada, " .. label .. " mexe")
			end
		end
		t.check(top > 1.6 and floor < -1 and bent > 35 and open < 15, `a ponta vai de {floor} a {top}, o pulso dobra {bent} e estica até {open}`)
		t.check((still.AsaD * WRIST).Y > 0.35 and (still.PontaD * TIP).Y < (still.AsaD * WRIST).Y + 0.05, "planando, a asa faz um M")
		-- o rabo torce para o lado da curva, e ela olha para os dois lados
		local a, b = posed("Gaivota", "Flap", 0, 0), posed("Gaivota", "Flap", 0, 0)
		CM.Pose("Gaivota", "Glide", 0, 1, a)
		CM.Pose("Gaivota", "Glide", 0, -1, b)
		t.check(a.Cauda.UpVector.X > 0.2 and b.Cauda.UpVector.X < -0.2, "o rabo na curva")
		local sides = {}
		for i = 0, 110 do
			local pose = posed("Gaivota", "Flap", 0, 0)
			CM.Pose("Gaivota", "Glide", i / 10, 1, pose)
			local x = pose.Cabeca.LookVector.X
			sides[if x > 0.4 then "d" elseif x < -0.4 then "e" else "-"] = true
		end
		t.check(sides.d and sides.e, "não olha para os dois lados")
		t.check(look_ok(LOOK.Gaivota), "a peça do bico (Extra) é uma junta, uma em cada OneIn")
	end

	-- o golfinho: reto ao sair e ao furar a água, dobrado no alto (o nariz e a cauda para baixo), um tchau com uma nadadeira só, e a cambalhota é uma volta
	-- inteira para a frente que acaba de cara para onde ele vai
	do
		local NOSE, FLUKE, FIN = Vector3.new(0, -0.07, -4.6), Vector3.new(0, 0, 4.6), Vector3.new(1.86, -1.2, -0.08)
		local function sag(u: number, speed: number?): (number, number)
			local at = frames("Golfinho", posed("Golfinho", "Leap", u, speed))
			return (at.Cabeca * NOSE).Y, (at.Cauda * FLUKE).Y
		end
		local nose, fluke = sag(0.48)
		t.check(nose < -1 and fluke < -1.4, `no alto ele não dobra: o nariz a {nose}, a cauda a {fluke}`)
		nose, fluke = sag(0.48, 0)
		t.check(math.abs(nose) < 0.5 and math.abs(fluke) < 0.9, "sem o arco (speed 0) ele continua dobrado")
		for _, u in { 0, 0.05, 0.96, 1 } do
			t.check(math.abs((sag(u))) < 0.75, "torto na água: " .. sag(u))
		end
		-- a cauda bate: vai e volta mais de uma vez antes de o corpo dobrar e na hora de entrar
		local turns, way, last = 0, 0, nil
		for i = 0, 200 do
			local _, y = sag(i / 200)
			local go = if last then math.sign(y - last) else 0
			if go ~= 0 and go ~= way then
				turns, way = turns + 1, go
			end
			last = y
		end
		t.check(turns >= 5, "a cauda bate " .. turns)
		local right, left, swing = {}, {}, 0
		for i = 36, 68 do
			local at = frames("Golfinho", posed("Golfinho", "Leap", i / 100))
			right[i] = (at.Corpo:Inverse() * at.NadadeiraD * FIN).Y
			left[i] = (at.Corpo:Inverse() * at.NadadeiraE * Vector3.new(-FIN.X, FIN.Y, FIN.Z)).Y
			swing = math.max(swing, math.abs(right[i] - left[i]))
		end
		t.check(swing > 0.35, "o tchau não aparece: " .. swing)
		local turned, before = 0, nil
		for i = 0, 200 do
			local up = posed("Golfinho", "Flip", i / 200).Corpo
			if before then
				local step = (before:Inverse() * up).LookVector
				t.check(step.Y <= 1e-6 and math.abs(step.X) < 1e-6, "a cambalhota volta para trás")
				turned += math.atan2(-step.Y, -step.Z)
			end
			before = up
		end
		t.check(math.abs(turned - 2 * math.pi) < 1e-3, "a cambalhota dá " .. math.deg(turned) .. " graus")
		t.check(LOOK.Golfinho.Flip > 0 and LOOK.Golfinho.Flip < 0.5, "a cambalhota é de vez em quando")
	end

	-- o peixe: no ar o corpo dobra para um lado e para o outro (o C de peixe assustado), as nadadeiras do peito batem juntas e a crista só levanta fora da água
	do
		local NOSE, TAIL, SPIKE = Vector3.new(0, -0.1, -1.46), Vector3.new(0, 0, 1.6), Vector3.new(0, 1.1, -0.04)
		local swaps, side, most, bow = 0, 0, 0, 0
		for i = 30, 74 do
			local at = frames("Peixe", posed("Peixe", "Leap", i / 100))
			local body = at.Corpo:Inverse()
			local tail = (body * at.Rabo * TAIL).X
			most = math.max(most, math.abs(tail))
			if math.abs(tail) > 0.2 and math.sign(tail) ~= side then
				swaps, side = swaps + 1, math.sign(tail)
			end
			if ((at.Corpo * NOSE).X > 0) == ((at.Rabo * TAIL).X > 0) then
				bow += 1
			end
			local up = CFrame.new(0, 0, 0.05):Inverse() * at.Corpo
			t.check(math.abs(math.deg(math.asin(up.LookVector.Y))) < 12, "o peixe empina no meio do salto")
		end
		t.check(swaps >= 3 and most > 0.55, `o corpo não dobra: {swaps} viradas, até {most}`)
		t.check(bow > 5, "a cabeça e o rabo nunca vão para o mesmo lado (o corpo em C)")
		local flaps, last, way = 0, nil, 0
		for i = 0, 200 do
			local out = posed("Peixe", "Leap", i / 200)
			local right, left = out.NadadeiraD.RightVector.Y, out.NadadeiraE.RightVector.Y
			t.check(math.abs(right + left) < 1e-6, "as nadadeiras do peito não batem juntas")
			local go = if last then math.sign(right - last) else 0
			if go ~= 0 and go ~= way then
				flaps, way = flaps + 1, go
			end
			last = right
		end
		t.check(flaps >= 10, "as nadadeiras batem só " .. flaps)
		local function crest(u: number): number
			local at = frames("Peixe", posed("Peixe", "Leap", u))
			return (at.Corpo:Inverse() * at.Crista * SPIKE).Y
		end
		t.check(crest(0) < crest(0.5) - 0.25 and math.abs(crest(1) - crest(0)) < 1e-6, `a crista: {crest(0)} na água, {crest(0.5)} no alto`)
	end

	-- quem fica parado (o porco do telhado do Banco): pisca rápido e de vez em quando, às vezes duas vezes; e abana as orelhas, que voltam ao lugar
	do
		local every, shut = 3.7, 0.13
		local closed, blinks, longest, run = 0, 0, 0, 0
		local frames_ = 60 * 111
		for i = 0, frames_ - 1 do
			if CM.Blink(i / 60, every, shut) then
				closed += 1
				run += 1
				longest = math.max(longest, run)
				blinks += if run == 1 then 1 else 0
			else
				run = 0
			end
		end
		t.check(blinks == 40, "em 30 vezes, 10 são de duas piscadas: deu " .. blinks) -- 111 s = 30 x 3,7
		t.check(closed / frames_ < 0.06 and longest / 60 <= shut + 1 / 60, `fica de olho fechado demais: {closed / frames_}, até {longest / 60} s`)
		local most, moving, last = 0, 0, 0
		for i = 0, 60 * 13 do
			local a = CM.EarFlap(i / 60, 6.5, 0.8, 2, 14)
			if a then
				moving += 1
				most = math.max(most, math.abs(a))
				t.check(math.abs(a - last) < 5, "a orelha pula")
			else
				t.check(math.abs(last) < 1.5, "a orelha para torta: " .. last)
			end
			last = a or 0
		end
		t.check(most > 9 and most <= 14 and moving < 60 * 0.8 * 2 + 4, `a orelha: até {most} graus, {moving} quadros mexendo`)
	end

	-- o passeio com o dono (CR.PetStep), num pedestre de verdade (o WalkPlan)
	local WalkPlan = t.require("ReplicatedStorage/Shared/WalkPlan")
	local PET, WALK = Config.Critters.Pets, Config.Pedestrians
	for _, kind in { "Cachorro", "Gato" } do
		local look = LOOK[kind]
		if look then
			local function stride(go: number): number
				return if go > 1 then CM.Stride(kind, "Trot", go - 1) else CM.Stride(kind, "Walk")
			end
			local lane = { A = { 0, 3, 0 }, B = { 60, 3, 0 }, Zone = 1, PetSide = 1 }
			local w = { Lane = 1, T = 0.1, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
			local seed = 7
			local function dice(a: number, b: number): number
				seed = (seed * 9301 + 49297) % 233280
				return a + (b - a) * seed / 233280
			end
			local tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
			local m = CR.Stroller(tx, tz, yaw)
			local pose = fresh(kind)
			local last: { [string]: any }? = nil
			local sat, habits, trots, far_, doing = 0, 0, 0, 0, false
			for k = 1, 30 * 120 do
				WalkPlan.Step(w, lane, 1 / 30, dice, WALK)
				tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
				local x, z, sit = m.X, m.Z, m.Sit
				local before = m.Yaw
				CR.PetStep(m, tx, tz, yaw, w.T * 60, 0, 1 / 30, dice, PET, look, stride)
				local moved = math.sqrt((m.X - x) ^ 2 + (m.Z - z) ^ 2)
				local d = math.sqrt((m.X - tx) ^ 2 + (m.Z - tz) ^ 2)
				far_ = math.max(far_, d)
				t.check(moved <= PET.Follow / 30 + 1e-6, "corre demais")
				t.check(math.abs((m.Yaw - before + math.pi) % (2 * math.pi) - math.pi) <= math.rad(look.Gait.Turn) / 30 + 1e-6, "vira de uma vez")
				t.check(sit < 0.35 or moved == 0, "desliza sentado")
				t.check(m.Go >= 0 and m.Go <= 3 and m.Sit >= 0 and m.Sit <= 1 and math.abs(m.Gaze) <= 1.1, "fora da conta")
				sat += if m.Sit == 1 then 1 else 0
				trots += if m.Go > 1.9 and m.Go < 2.2 then 1 else 0
				if m.Habit and not doing then
					habits += 1
				end
				doing = m.Habit ~= nil
				t.check(not doing or m.Sit > 0.9, "a mania é sentado")
				-- nenhuma peça pula de um quadro para o outro: nem trocando de passo, nem sentando, nem com a mania cortada no meio
				CM.Stroll(kind, m, look.Rest.Habit, k / 30, 1 / 30, pose)
				local at = frames(kind, pose)
				if last then
					for label in at do
						t.check(gap(at[label], last[label]) < 1.6, `{kind}: {label} pula {gap(at[label], last[label])} no quadro {k} (Go {m.Go}, Sit {m.Sit}, mania {m.Habit})`)
					end
				end
				last = at
			end
			t.check(sat > 30 * 6 and habits >= 2 and trots > 30 * 50, `{kind}: senta {sat / 30} s, {habits} manias, trota {trots / 30} s`)
			t.check(far_ < 3, `{kind}: fica {far_} studs para trás`)
			-- o alarme: o dono corre a 14 studs/s, e ele vai junto, correndo
			w.T, w.Dir, w.Wait = 0.05, 1, 0
			tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
			m = CR.Stroller(tx, tz, yaw)
			WalkPlan.Flee(w, lane, -5, 0, WALK)
			local top = 0
			for _ = 1, 30 * 3 do
				WalkPlan.Step(w, lane, 1 / 30, dice, WALK)
				tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
				CR.PetStep(m, tx, tz, yaw, w.T * 60, 0, 1 / 30, dice, PET, look, stride)
				top = math.max(top, m.Go)
				t.check(math.sqrt((m.X - tx) ^ 2 + (m.Z - tz) ^ 2) < 4, "fica para trás na corrida")
			end
			t.check(top > 2.8, kind .. " não corre: " .. top)
		end
	end

	-- arrancando, parando, mudando de passo e virando para trás: a pata que está no chão fica onde pisou, no mundo, em qualquer velocidade de tela. O dono
	-- vai e volta numa pista curta, para no meio dela e às vezes corre
	for _, kind in { "Cachorro", "Gato" } do
		local look = LOOK[kind]
		local function stride(go: number): number
			return if go > 1 then CM.Stride(kind, "Trot", go - 1) else CM.Stride(kind, "Walk")
		end
		for _, fps in { 60, 30, 20 } do
			local lane = { A = { 0, 3, 0 }, B = { 27, 3, 0 }, Zone = 1, PetSide = 1 }
			local w = { Lane = 1, T = 0.1, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
			local seed = 11
			local function dice(a: number, b: number): number
				seed = (seed * 9301 + 49297) % 233280
				return a + (b - a) * seed / 233280
			end
			local tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
			local m = CR.Stroller(tx, tz, yaw)
			local pose = fresh(kind)
			local before: { [string]: { number } } = {}
			local steps, still, turned, home, low_ = 0, 0, 0, 0, 0
			for k = 1, fps * 90 do
				local clock = k / fps
				if clock % 15 < 1 / fps then
					WalkPlan.Flee(w, lane, w.T * 27 - 5 * w.Dir, 0, WALK)
				end
				-- anda, para 1,5 s, anda: a cada 4 s
				if clock % 4 > 1.5 or w.FleeLeft > 0 then
					WalkPlan.Step(w, lane, 1 / fps, dice, WALK)
				end
				tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
				local was = m.Yaw
				CR.PetStep(m, tx, tz, yaw, w.T * 27, 0, 1 / fps, dice, PET, look, stride)
				CM.Stroll(kind, m, look.Rest.Habit, clock, 1 / fps, pose)
				turned += math.abs((m.Yaw - was + math.pi) % (2 * math.pi) - math.pi)
				local at = frames(kind, pose)
				local world = CFrame.new(m.X, 0, m.Z) * CFrame.Angles(0, m.Yaw, 0)
				local touching = 0
				for label, sole in SOLES[kind] do
					local floor = false
					for n, p in points(sole) do
						local spot = world * (at[label] * Vector3.new(p[1], p[2], p[3]))
						t.check(spot.Y > -0.012, `{kind} a {fps}: {label} afunda {spot.Y} no quadro {k}`)
						local key = label .. n
						local b = before[key]
						if spot.Y < 0.004 then
							floor = true
							-- numa pisada inteira, menos o quadro em que ela chega e o em que ela já está saindo do chão
							if b and b[4] < 0 then
								before[key] = { spot.X, spot.Z, 0, 0 }
							elseif b then
								local slid = b[3] + b[4]
								t.check(slid < 0.03, `{kind} a {fps}: {label} patina {slid} numa pisada (quadro {k - 1}, Go {m.Go}, Amp {m.Amp})`)
								steps += 1
								before[key] = { spot.X, spot.Z, slid, math.sqrt((spot.X - b[1]) ^ 2 + (spot.Z - b[2]) ^ 2) }
							else
								before[key] = { spot.X, spot.Z, 0, -1 }
							end
						else
							before[key] = nil :: any
						end
						-- parado há um tempinho (antes de sentar), as quatro patas já voltaram para o lugar delas
						if m.Go == 0 and m.Sit == 0 and m.Still > 0.34 then
							still += 1
							local q = at[label] * Vector3.new(p[1], p[2], p[3])
							home += if math.abs(q.X - p[1]) < 0.035 and math.abs(q.Z - p[3]) < 0.035 and q.Y < 0.02 then 1 else 0
						end
					end
					touching += if floor then 1 else 0
				end
				low_ += if touching == 0 and m.Go > 0 and m.Go < 1.5 then 1 else 0
			end
			t.check(steps > fps * 90 and turned > 15 and still > 5, `{kind} a {fps}: {steps} pisadas, virou {turned}, parado {still}`)
			t.check(home == still, `{kind} a {fps}: ao parar, {still - home} de {still} patas fora do lugar`)
			t.check(low_ < 0.05 * fps * 90, `{kind} a {fps}: andando devagar, {low_} quadros sem pata no chão`)
		end
	end

	-- a corrida da meia-volta: o dono vira para trás de repente e o bicho corre para o outro lado dele. Com os quadros tortos de uma tela de verdade, quem
	-- olha não vê pata nenhuma encostar no chão e escorregar, nem no quadro em que ela chega, nem no em que ela sai: a pisada inteira conta (no cachorro, a
	-- ponta do dedo; no gato, o meio da pata, que rola do calcanhar para o dedo)
	for _, kind in { "Cachorro", "Gato" } do
		local look = LOOK[kind]
		local function stride(go: number): number
			return if go > 1 then CM.Stride(kind, "Trot", go - 1) else CM.Stride(kind, "Walk")
		end
		local worst, count, ran, note = 0, 0, 0, ""
		for start = 1, 24 do
			local seed = start * 77
			local function dice(a: number, b: number): number
				seed = (seed * 9301 + 49297) % 233280
				return a + (b - a) * seed / 233280
			end
			local lane = { A = { 0, 3, 0 }, B = { 60, 3, 0 }, Zone = 1, PetSide = 1 }
			local w = { Lane = 1, T = 0.2, Dir = 1, Speed = 5, Wait = 0, FleeLeft = 0, Outfit = 1 }
			local tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
			local m = CR.Stroller(tx, tz, yaw)
			local pose = fresh(kind)
			local clock, dt = 0, 0
			local feet: { [string]: any } = {}
			while clock < 5.6 do
				-- 60 quadros por segundo, tortos, e de vez em quando um mais longo; a tela só anda quando junta 1/30 s
				local frame = if dice(0, 1) < 0.04 then dice(0.03, 0.05) else dice(0.012, 0.022)
				clock += frame
				dt += frame
				w.Dir = if clock < 2.5 then 1 else -1
				w.T += if clock < 5 then w.Dir * 5 * frame / 60 else 0
				if dt >= 1 / 30 then
					tx, _, tz, yaw = CR.PetSpot(w, lane, PET)
					CR.PetStep(m, tx, tz, yaw, w.T * 60, 0, dt, dice, PET, look, stride)
					CM.Stroll(kind, m, look.Rest.Habit, clock, dt, pose)
					ran = math.max(ran, m.Go)
					local at = frames(kind, pose)
					local world = CFrame.new(m.X, 0, m.Z) * CFrame.Angles(0, m.Yaw, 0)
					for label, sole in SOLES[kind] do
						local low, middle = 9, Vector3.new(0, 0, 0)
						local list = points(sole)
						for _, p in list do
							local spot = world * (at[label] * Vector3.new(p[1], p[2], p[3]))
							low, middle = math.min(low, spot.Y), middle + spot / #list
						end
						local f = feet[label]
						if low >= 0.004 then
							feet[label] = nil
						elseif not f then
							feet[label] = { X = middle.X, Z = middle.Z, Slid = 0 }
							count += 1
						else
							f.Slid += math.sqrt((middle.X - f.X) ^ 2 + (middle.Z - f.Z) ^ 2)
							f.X, f.Z = middle.X, middle.Z
							if f.Slid > worst then
								worst, note = f.Slid, `{label} aos {clock} s, começo {start}, Go {m.Go}`
							end
						end
					end
					dt = 0
				end
			end
		end
		t.check(count > 1500 and ran > 2.2, `{kind}: {count} pisadas, o mais depressa foi {ran}`)
		t.check(worst < 0.03, `{kind}: na meia-volta a pata encosta e escorrega {worst} ({note})`)
	end
end
